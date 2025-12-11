import discord
from discord import app_commands
from discord.ext import commands
import sys
import os


sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from services.item_service import ItemService
from services.bill_service import BillService
from .utils import (
    format_amount,
    format_datetime,
    format_split_method,
    create_embed,
    create_error_embed,
    create_success_embed,
    truncate_text,
)


class ItemsCog(commands.Cog, name="項目管理"):
    """項目管理相關指令"""

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(name="查看項目", description="查看帳單中的所有項目")
    @app_commands.describe(帳單id="要查看的帳單 ID")
    async def view_items(self, interaction: discord.Interaction, 帳單id: str):
        """查看項目列表"""
        await interaction.response.defer()

        try:
            bill = await BillService.get_bill(帳單id)

            if not bill:
                await interaction.followup.send(
                    embed=create_error_embed("找不到該帳單")
                )
                return

            items = await ItemService.list_items_by_bill(帳單id)

            if not items:
                await interaction.followup.send(
                    embed=create_embed(
                        title=f"🛒 {bill.get('title', '帳單')} - 項目列表",
                        description="此帳單還沒有任何項目\n使用前端網頁新增項目吧！",
                        color=discord.Color.blue(),
                    )
                )
                return

            embed = create_embed(
                title=f"🛒 {truncate_text(bill.get('title', '帳單'), 50)} - 項目列表",
                description=f"共 {len(items)} 項 | 總金額: {format_amount(bill.get('total_amount', 0))}",
                color=discord.Color.blue(),
            )

            for i, item in enumerate(items, 1):
                amount_text = format_amount(item.get("amount", 0))
                split_method = format_split_method(item.get("split_method", "equal"))
                participants_count = len(item.get("participants", []))

                description = f"💰 {amount_text} | {split_method}\n"
                description += f"👥 {participants_count} 人分擔"

                if item.get("notes"):
                    description += f"\n📝 {truncate_text(item['notes'], 50)}"

                embed.add_field(
                    name=f"{i}. {truncate_text(item.get('name', '未命名'), 50)}",
                    value=description,
                    inline=False,
                )

            view = ItemListView(items=items, bill_id=帳單id)

            await interaction.followup.send(embed=embed, view=view)

        except Exception as e:
            await interaction.followup.send(
                embed=create_error_embed(f"查詢項目時發生錯誤: {str(e)}")
            )

    @app_commands.command(name="項目詳情", description="查看單個項目的詳細資訊")
    @app_commands.describe(項目id="要查看的項目 ID")
    async def item_detail(self, interaction: discord.Interaction, 項目id: str):
        """查看項目詳情"""
        await interaction.response.defer()

        try:
            item = await ItemService.get_item(項目id)

            if not item:
                await interaction.followup.send(
                    embed=create_error_embed("找不到該項目")
                )
                return

            embed = create_embed(
                title=f"🛒 {item.get('name', '項目')}",
                description=item.get("notes", "無備註"),
                color=discord.Color.blue(),
            )

            embed.add_field(
                name="💰 金額", value=format_amount(item.get("amount", 0)), inline=True
            )
            embed.add_field(
                name="📊 分擔方式",
                value=format_split_method(item.get("split_method", "equal")),
                inline=True,
            )

            participants = item.get("participants", [])
            if participants:
                participants_text = ""
                for p in participants[:10]:
                    user_id = p.get("user_id")
                    share = format_amount(p.get("share_amount", 0))
                    participants_text += f"• <@{user_id}> - {share}\n"

                if len(participants) > 10:
                    participants_text += f"...還有 {len(participants) - 10} 人"

                embed.add_field(
                    name=f"👥 分擔詳情 ({len(participants)} 人)",
                    value=participants_text,
                    inline=False,
                )

            if "created_at" in item:
                embed.add_field(
                    name="🕐 建立時間",
                    value=format_datetime(item["created_at"]),
                    inline=True,
                )

            view = ItemDetailView(item_id=項目id, bill_id=item.get("bill_id"))

            await interaction.followup.send(embed=embed, view=view)

        except Exception as e:
            await interaction.followup.send(
                embed=create_error_embed(f"查看項目時發生錯誤: {str(e)}")
            )

    @app_commands.command(name="刪除項目", description="刪除指定的項目")
    @app_commands.describe(項目id="要刪除的項目 ID")
    async def delete_item(self, interaction: discord.Interaction, 項目id: str):
        """刪除項目"""
        await interaction.response.defer()

        try:
            item = await ItemService.get_item(項目id)

            if not item:
                await interaction.followup.send(
                    embed=create_error_embed("找不到該項目")
                )
                return

            bill = await BillService.get_bill(item.get("bill_id"))

            if not bill:
                await interaction.followup.send(
                    embed=create_error_embed("找不到對應的帳單")
                )
                return

            if bill.get("creator_id") != str(interaction.user.id):
                await interaction.followup.send(
                    embed=create_error_embed("只有帳單創建者可以刪除項目")
                )
                return

            view = ConfirmDeleteItemView(
                item_id=項目id,
                item_name=item.get("name", ""),
                item_amount=item.get("amount", 0),
            )

            embed = create_embed(
                title="⚠️ 確認刪除",
                description=f"確定要刪除項目 **{item.get('name')}** 嗎？\n\n"
                f"金額: {format_amount(item.get('amount', 0))}\n"
                f"此操作無法復原，帳單總金額將會重新計算。",
                color=discord.Color.orange(),
            )

            await interaction.followup.send(embed=embed, view=view)

        except Exception as e:
            await interaction.followup.send(
                embed=create_error_embed(f"刪除項目時發生錯誤: {str(e)}")
            )


class ItemListView(discord.ui.View):
    def __init__(self, items: list, bill_id: str):
        super().__init__(timeout=300)
        self.items = items
        self.bill_id = bill_id

    @discord.ui.button(label="📋 返回帳單", style=discord.ButtonStyle.secondary)
    async def back_to_bill(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ):
        """返回帳單按鈕"""
        await interaction.response.send_message(
            f"請使用 `/查看帳單 {self.bill_id}` 指令查看帳單詳情", ephemeral=True
        )


class ItemDetailView(discord.ui.View):
    def __init__(self, item_id: str, bill_id: str):
        super().__init__(timeout=300)
        self.item_id = item_id
        self.bill_id = bill_id

    @discord.ui.button(label="🗑️ 刪除項目", style=discord.ButtonStyle.danger)
    async def delete_item(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ):
        """刪除項目按鈕"""
        await interaction.response.send_message(
            f"請使用 `/刪除項目 {self.item_id}` 指令刪除此項目", ephemeral=True
        )

    @discord.ui.button(label="📋 返回列表", style=discord.ButtonStyle.secondary)
    async def back_to_list(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ):
        """返回列表按鈕"""
        await interaction.response.send_message(
            f"請使用 `/查看項目 {self.bill_id}` 指令查看項目列表", ephemeral=True
        )


class ConfirmDeleteItemView(discord.ui.View):
    def __init__(self, item_id: str, item_name: str, item_amount: int):
        super().__init__(timeout=60)
        self.item_id = item_id
        self.item_name = item_name
        self.item_amount = item_amount

    @discord.ui.button(label="確定刪除", style=discord.ButtonStyle.danger)
    async def confirm(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ):
        """確認刪除"""
        try:
            success = await ItemService.delete_item(self.item_id)

            if success:
                await interaction.response.edit_message(
                    embed=create_success_embed(
                        f"已成功刪除項目 **{self.item_name}**\n"
                        f"金額: {format_amount(self.item_amount)}"
                    ),
                    view=None,
                )
            else:
                await interaction.response.edit_message(
                    embed=create_error_embed("刪除失敗，項目可能已被刪除"), view=None
                )
        except Exception as e:
            await interaction.response.edit_message(
                embed=create_error_embed(f"刪除時發生錯誤: {str(e)}"), view=None
            )

    @discord.ui.button(label="取消", style=discord.ButtonStyle.secondary)
    async def cancel(self, interaction: discord.Interaction, button: discord.ui.Button):
        """取消刪除"""
        await interaction.response.edit_message(
            embed=create_embed(
                title="❌ 已取消",
                description="已取消刪除項目",
                color=discord.Color.grey(),
            ),
            view=None,
        )


async def setup(bot: commands.Bot):
    await bot.add_cog(ItemsCog(bot))
