import discord
from discord import app_commands
from discord.ext import commands
import sys
import os


sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from services.bill_service import BillService
from .utils import (
    format_amount,
    format_datetime,
    format_bill_status,
    create_embed,
    create_error_embed,
    create_success_embed,
    truncate_text,
)


class BillsCog(commands.Cog, name="帳單管理"):
    """帳單管理相關指令"""

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(name="查看帳單", description="查看帳單詳情")
    @app_commands.describe(帳單id="要查看的帳單 ID")
    async def view_bill(self, interaction: discord.Interaction, 帳單id: str):
        """查看帳單詳情"""
        await interaction.response.defer()

        try:
            bill = await BillService.get_bill_with_items(帳單id)

            if not bill:
                await interaction.followup.send(
                    embed=create_error_embed("找不到該帳單")
                )
                return

            embed = create_embed(
                title=f"📋 {bill['title']}",
                description=bill.get("description", "無描述"),
                color=discord.Color.blue(),
            )

            embed.add_field(
                name="💰 總金額",
                value=format_amount(bill.get("total_amount", 0)),
                inline=True,
            )
            embed.add_field(
                name="📊 狀態",
                value=format_bill_status(bill.get("status", "open")),
                inline=True,
            )
            embed.add_field(
                name="📝 項目數", value=f"{len(bill.get('items', []))} 項", inline=True
            )

            participants = bill.get("participants", [])
            if participants:
                participants_text = "\n".join([f"• <@{p}>" for p in participants[:10]])
                if len(participants) > 10:
                    participants_text += f"\n...還有 {len(participants) - 10} 人"
                embed.add_field(
                    name=f"👥 參與者 ({len(participants)} 人)",
                    value=participants_text,
                    inline=False,
                )

            items = bill.get("items", [])
            if items:
                items_text = ""
                for i, item in enumerate(items[:5], 1):
                    items_text += (
                        f"{i}. {item['name']} - {format_amount(item['amount'])}\n"
                    )
                if len(items) > 5:
                    items_text += f"...還有 {len(items) - 5} 項"
                embed.add_field(name="🛒 項目列表", value=items_text, inline=False)

            if "created_at" in bill:
                embed.add_field(
                    name="🕐 建立時間",
                    value=format_datetime(bill["created_at"]),
                    inline=True,
                )

            view = BillView(bill_id=帳單id, bill=bill)

            await interaction.followup.send(embed=embed, view=view)

        except Exception as e:
            await interaction.followup.send(
                embed=create_error_embed(f"查看帳單時發生錯誤: {str(e)}")
            )

    @app_commands.command(name="我的帳單", description="列出你相關的所有帳單")
    async def my_bills(self, interaction: discord.Interaction):
        """列出使用者相關的帳單"""
        await interaction.response.defer()

        try:
            discord_id = str(interaction.user.id)

            bills = await BillService.list_bills(user_id=discord_id, skip=0, limit=10)

            if not bills:
                await interaction.followup.send(
                    embed=create_embed(
                        title="📋 我的帳單",
                        description="你還沒有任何帳單\n使用前端網頁建立第一個帳單吧！",
                        color=discord.Color.blue(),
                    )
                )
                return

            embed = create_embed(
                title="📋 我的帳單",
                description=f"找到 {len(bills)} 個帳單",
                color=discord.Color.blue(),
            )

            for i, bill in enumerate(bills, 1):
                status = format_bill_status(bill.get("status", "open"))
                amount = format_amount(bill.get("total_amount", 0))
                title = truncate_text(bill.get("title", "未命名帳單"), 50)

                embed.add_field(
                    name=f"{i}. {title}",
                    value=f"{status} | {amount}\n建立於: {format_datetime(bill.get('created_at'))}",
                    inline=False,
                )

            await interaction.followup.send(embed=embed)

        except Exception as e:
            await interaction.followup.send(
                embed=create_error_embed(f"查詢帳單時發生錯誤: {str(e)}")
            )

    @app_commands.command(name="刪除帳單", description="刪除指定的帳單")
    @app_commands.describe(帳單id="要刪除的帳單 ID")
    async def delete_bill(self, interaction: discord.Interaction, 帳單id: str):
        """刪除帳單"""
        await interaction.response.defer()

        try:
            # 取得帳單資訊
            bill = await BillService.get_bill(帳單id)

            if not bill:
                await interaction.followup.send(
                    embed=create_error_embed("找不到該帳單")
                )
                return

            # 檢查權限（只有創建者可以刪除）
            if bill.get("creator_id") != str(interaction.user.id):
                await interaction.followup.send(
                    embed=create_error_embed("只有帳單創建者可以刪除帳單")
                )
                return

            # 建立確認 View
            view = ConfirmDeleteView(bill_id=帳單id, bill_title=bill.get("title", ""))

            embed = create_embed(
                title="⚠️ 確認刪除",
                description=f"確定要刪除帳單 **{bill.get('title')}** 嗎？\n\n"
                f"此操作將同時刪除所有相關項目，且無法復原。",
                color=discord.Color.orange(),
            )

            await interaction.followup.send(embed=embed, view=view)

        except Exception as e:
            await interaction.followup.send(
                embed=create_error_embed(f"刪除帳單時發生錯誤: {str(e)}")
            )


class BillView(discord.ui.View):
    def __init__(self, bill_id: str, bill: dict):
        super().__init__(timeout=300)  # 5 分鐘超時
        self.bill_id = bill_id
        self.bill = bill

    @discord.ui.button(label="🛒 查看項目", style=discord.ButtonStyle.primary)
    async def view_items(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ):
        """查看項目按鈕"""
        # 觸發查看項目指令
        await interaction.response.send_message(
            f"請使用 `/查看項目 {self.bill_id}` 指令查看項目列表", ephemeral=True
        )

    @discord.ui.button(label="💰 結算", style=discord.ButtonStyle.success)
    async def settle(self, interaction: discord.Interaction, button: discord.ui.Button):
        """結算按鈕"""
        if self.bill.get("status") == "settled":
            await interaction.response.send_message(
                "此帳單已結算，使用 `/結算` 指令查看結算結果", ephemeral=True
            )
        else:
            await interaction.response.send_message(
                f"請使用 `/結算 {self.bill_id}` 指令進行結算", ephemeral=True
            )


class ConfirmDeleteView(discord.ui.View):
    def __init__(self, bill_id: str, bill_title: str):
        super().__init__(timeout=60)
        self.bill_id = bill_id
        self.bill_title = bill_title

    @discord.ui.button(label="確定刪除", style=discord.ButtonStyle.danger)
    async def confirm(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ):
        """確認刪除"""
        try:
            success = await BillService.delete_bill(self.bill_id)

            if success:
                await interaction.response.edit_message(
                    embed=create_success_embed(f"已成功刪除帳單 **{self.bill_title}**"),
                    view=None,
                )
            else:
                await interaction.response.edit_message(
                    embed=create_error_embed("刪除失敗，帳單可能已被刪除"), view=None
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
                description="已取消刪除帳單",
                color=discord.Color.grey(),
            ),
            view=None,
        )


async def setup(bot: commands.Bot):
    await bot.add_cog(BillsCog(bot))
