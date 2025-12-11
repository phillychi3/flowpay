import os
import tempfile
import discord
from discord import app_commands
from discord.ext import commands
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from services.ocr_service import OCRService
from services.bill_service import BillService
from services.item_service import ItemService
from models import ItemCreate, ItemParticipant, SplitMethod
from models.ocr import OCRItem
from .utils import (
    format_amount,
    create_embed,
    create_error_embed,
    create_success_embed,
)


MAX_FILE_SIZE = int(os.getenv("OCR_MAX_FILE_SIZE", str(10 * 1024 * 1024)))  # 10MB
TEMP_DIR = os.getenv("OCR_TEMP_DIR", tempfile.gettempdir() + "/ocr_uploads")
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}


os.makedirs(TEMP_DIR, exist_ok=True)


class OCRCog(commands.Cog, name="收據辨識"):
    """收據圖片 OCR 辨識功能"""

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(name="掃描收據", description="上傳收據圖片進行 OCR 辨識")
    @app_commands.describe(
        圖片="收據圖片 (支援 jpg, png, webp)",
        帳單id="要新增項目的帳單 ID（可選）",
    )
    async def scan_receipt(
        self,
        interaction: discord.Interaction,
        圖片: discord.Attachment,
        帳單id: str | None = None,
    ):
        """掃描收據並辨識項目"""
        await interaction.response.defer()

        if not 圖片.filename:
            error_embed = create_error_embed("請上傳有效的圖片")
            await interaction.followup.send(embed=error_embed)
            return

        ext = os.path.splitext(圖片.filename)[1].lower()
        if ext not in ALLOWED_EXTENSIONS:
            await interaction.followup.send(
                embed=create_error_embed(
                    f"不支援的檔案格式\n支援格式: {', '.join(ALLOWED_EXTENSIONS)}"
                )
            )
            return

        if 圖片.size > MAX_FILE_SIZE:
            await interaction.followup.send(
                embed=create_error_embed(
                    f"檔案過大\n最大限制: {MAX_FILE_SIZE // 1024 // 1024}MB"
                )
            )
            return

        temp_path = None
        try:
            from pathlib import Path

            temp_path = os.path.join(TEMP_DIR, f"ocr_{os.urandom(8).hex()}{ext}")
            await 圖片.save(Path(temp_path))

            processing_embed = create_embed(
                title="🔍 處理中...",
                description="正在辨識收據內容，請稍候...",
                color=discord.Color.orange(),
            )
            await interaction.edit_original_response(embed=processing_embed)

            result = await OCRService.process_receipt(temp_path)

            if not result.items:
                await interaction.edit_original_response(
                    embed=create_error_embed(
                        "無法辨識收據內容\n請確認圖片清晰且包含項目資訊"
                    )
                )
                return

            if 帳單id:
                bill = await BillService.get_bill(帳單id)
                if not bill:
                    await interaction.edit_original_response(
                        embed=create_error_embed("找不到指定的帳單")
                    )
                    return

                embed = self._create_result_embed(result, bill.get("title", "帳單"))

                view = OCRConfirmView(
                    result.items,
                    帳單id,
                    bill.get("creator_id", str(interaction.user.id)),
                    bill.get("participants", []),
                )
                await interaction.edit_original_response(embed=embed, view=view)
            else:
                embed = self._create_result_embed(result)
                await interaction.edit_original_response(embed=embed)

        except ValueError as e:
            await interaction.edit_original_response(embed=create_error_embed(str(e)))
        except Exception as e:
            await interaction.edit_original_response(
                embed=create_error_embed(f"辨識失敗: {str(e)}")
            )
        finally:
            if temp_path and os.path.exists(temp_path):
                try:
                    os.remove(temp_path)
                except OSError:
                    pass

    def _create_result_embed(
        self, result, bill_title: str | None = None
    ) -> discord.Embed:
        title = "📝 辨識結果"
        if bill_title:
            title += f" - {bill_title}"

        description = f"使用引擎: **{result.engine_used.value}**\n"
        description += f"處理時間: **{result.processing_time:.1f}秒**\n"
        description += f"總金額: **{format_amount(result.total_amount)}**"

        embed = create_embed(
            title=title,
            description=description,
            color=discord.Color.green(),
        )

        # 列出辨識的項目
        items_text = ""
        for i, item in enumerate(result.items, 1):
            confidence_emoji = "🟢" if item.confidence >= 0.8 else "🟡"
            items_text += f"{i}. {item.name} - {format_amount(item.amount)} "
            items_text += f"{confidence_emoji} {item.confidence:.0%}\n"

        if items_text:
            embed.add_field(
                name=f"📋 項目 ({len(result.items)} 項)",
                value=items_text[:1024],
                inline=False,
            )

        return embed


class OCRConfirmView(discord.ui.View):
    def __init__(
        self,
        items: list[OCRItem],
        bill_id: str,
        payer_id: str,
        participants: list[str],
    ):
        super().__init__(timeout=300)
        self.items = items
        self.bill_id = bill_id
        self.payer_id = payer_id
        self.participants = participants

    @discord.ui.button(
        label="確認新增",
        style=discord.ButtonStyle.success,
        emoji="✅",
    )
    async def confirm(
        self, interaction: discord.Interaction, _button: discord.ui.Button
    ):
        """確認新增項目到帳單"""
        await interaction.response.defer()

        try:
            added_count = 0
            for ocr_item in self.items:
                item_data = ItemCreate(
                    name=ocr_item.name,
                    amount=ocr_item.amount,
                    payer_id=self.payer_id,
                    split_method=SplitMethod.EQUAL,
                    participants=[
                        ItemParticipant(user_id=p, shares=1.0)
                        for p in self.participants
                    ],
                    description=f"OCR 辨識 (信心度: {ocr_item.confidence:.0%})",
                )
                await ItemService.create_item(self.bill_id, item_data)
                added_count += 1

            embed = create_success_embed(f"成功新增 {added_count} 個項目到帳單！")
            self.stop()
            await interaction.edit_original_response(embed=embed, view=None)

        except Exception as e:
            await interaction.followup.send(
                embed=create_error_embed(f"新增失敗: {str(e)}"),
                ephemeral=True,
            )

    @discord.ui.button(
        label="取消",
        style=discord.ButtonStyle.secondary,
        emoji="❌",
    )
    async def cancel(
        self, interaction: discord.Interaction, _button: discord.ui.Button
    ):
        """取消操作"""
        embed = create_embed(
            title="❌ 已取消",
            description="辨識結果未新增到帳單",
            color=discord.Color.red(),
        )
        self.stop()
        await interaction.response.edit_message(embed=embed, view=None)


async def setup(bot: commands.Bot):
    await bot.add_cog(OCRCog(bot))
