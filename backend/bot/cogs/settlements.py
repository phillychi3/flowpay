import discord
from discord import app_commands
from discord.ext import commands
import sys
import os


sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from services.settlement_service import SettlementService
from services.bill_service import BillService
from .utils import (
    format_amount,
    format_datetime,
    create_embed,
    create_error_embed,
    truncate_text,
)


class SettlementsCog(commands.Cog, name="結算管理"):
    """結算相關指令"""

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(name="結算", description="計算並顯示帳單的結算結果")
    @app_commands.describe(帳單id="要結算的帳單 ID")
    async def settle(self, interaction: discord.Interaction, 帳單id: str):
        """結算帳單"""
        await interaction.response.defer()

        try:
            bill = await BillService.get_bill(帳單id)

            if not bill:
                await interaction.followup.send(
                    embed=create_error_embed("找不到該帳單")
                )
                return

            existing_settlement = await SettlementService.get_settlement_by_bill(帳單id)

            if existing_settlement:
                await self._show_settlement(interaction, existing_settlement, bill)
                return

            settlement = await SettlementService.create_settlement(帳單id)

            if not settlement:
                await interaction.followup.send(
                    embed=create_error_embed("結算失敗，請確認帳單中有項目")
                )
                return

            await BillService.update_bill(帳單id, {"status": "settled"})

            await self._show_settlement(interaction, settlement, bill)

        except Exception as e:
            await interaction.followup.send(
                embed=create_error_embed(f"結算時發生錯誤: {str(e)}")
            )

    async def _show_settlement(
        self, interaction: discord.Interaction, settlement: dict, bill: dict
    ):
        """顯示結算結果"""

        embed = create_embed(
            title=f"💰 結算結果 - {truncate_text(bill.get('title', '帳單'), 50)}",
            description=f"總金額: {format_amount(settlement.get('total_amount', 0))}",
            color=discord.Color.green(),
        )

        balances = settlement.get("balances", [])
        if balances:
            to_receive = []
            to_pay = []

            for balance in balances:
                user_id = balance.get("user_id")
                amount = balance.get("balance", 0)

                if amount > 0:
                    to_receive.append((user_id, amount))
                elif amount < 0:
                    to_pay.append((user_id, abs(amount)))

            # 應收款項
            if to_receive:
                receive_text = ""
                for user_id, amount in sorted(
                    to_receive, key=lambda x: x[1], reverse=True
                ):
                    receive_text += f"• <@{user_id}> **+{format_amount(amount)}** ✅\n"
                embed.add_field(name="💚 應收款項", value=receive_text, inline=False)

            # 應付款項
            if to_pay:
                pay_text = ""
                for user_id, amount in sorted(to_pay, key=lambda x: x[1], reverse=True):
                    pay_text += f"• <@{user_id}> **-{format_amount(amount)}** ❌\n"
                embed.add_field(name="❤️ 應付款項", value=pay_text, inline=False)

        transactions = settlement.get("transactions", [])
        if transactions:
            transactions_text = ""
            for i, txn in enumerate(transactions, 1):
                from_user = txn.get("from_user_id")
                to_user = txn.get("to_user_id")
                amount = format_amount(txn.get("amount", 0))

                transactions_text += (
                    f"{i}. <@{from_user}> → <@{to_user}> **{amount}**\n"
                )

            embed.add_field(
                name=f"💸 最優轉帳方案 ({len(transactions)} 筆)",
                value=transactions_text,
                inline=False,
            )
        else:
            embed.add_field(
                name="💸 轉帳方案", value="無需轉帳（所有人已結清）", inline=False
            )

        stats_text = f"• 參與人數: {len(balances)} 人\n"
        stats_text += f"• 轉帳次數: {len(transactions)} 筆\n"

        if "created_at" in settlement:
            stats_text += f"• 結算時間: {format_datetime(settlement['created_at'])}"

        embed.add_field(name="📊 統計資訊", value=stats_text, inline=False)

        view = SettlementView(
            settlement_id=str(settlement.get("_id")), bill_id=str(bill.get("_id"))
        )

        await interaction.followup.send(embed=embed, view=view)

    @app_commands.command(name="查看結算", description="查看已完成的結算結果")
    @app_commands.describe(結算id="結算 ID")
    async def view_settlement(self, interaction: discord.Interaction, 結算id: str):
        """查看結算詳情"""
        await interaction.response.defer()

        try:
            settlement = await SettlementService.get_settlement(結算id)

            if not settlement:
                await interaction.followup.send(
                    embed=create_error_embed("找不到該結算記錄")
                )
                return

            bill_id = settlement.get("bill_id")
            bill = await BillService.get_bill(bill_id)

            if not bill:
                bill = {"title": "未知帳單", "_id": bill_id}

            await self._show_settlement(interaction, settlement, bill)

        except Exception as e:
            await interaction.followup.send(
                embed=create_error_embed(f"查看結算時發生錯誤: {str(e)}")
            )

    @app_commands.command(name="我的結算", description="查看你的所有結算記錄")
    async def my_settlements(self, interaction: discord.Interaction):
        """查看使用者的結算記錄"""
        await interaction.response.defer()

        try:
            discord_id = str(interaction.user.id)

            bills = await BillService.list_bills(user_id=discord_id, skip=0, limit=50)

            if not bills:
                await interaction.followup.send(
                    embed=create_embed(
                        title="💰 我的結算",
                        description="你還沒有任何結算記錄",
                        color=discord.Color.blue(),
                    )
                )
                return

            settlements = []
            for bill in bills:
                bill_id = str(bill.get("_id"))
                settlement = await SettlementService.get_settlement_by_bill(bill_id)
                if settlement:
                    settlements.append({"settlement": settlement, "bill": bill})

            if not settlements:
                await interaction.followup.send(
                    embed=create_embed(
                        title="💰 我的結算",
                        description="你的帳單還沒有結算記錄\n使用 `/結算` 指令進行結算吧！",
                        color=discord.Color.blue(),
                    )
                )
                return

            embed = create_embed(
                title="💰 我的結算",
                description=f"共 {len(settlements)} 筆結算記錄",
                color=discord.Color.blue(),
            )

            for i, item in enumerate(settlements[:10], 1):
                settlement = item["settlement"]
                bill = item["bill"]

                balances = settlement.get("balances", [])
                user_balance = next(
                    (b for b in balances if b.get("user_id") == discord_id), None
                )

                balance_text = "已結清"
                if user_balance:
                    amount = user_balance.get("balance", 0)
                    if amount > 0:
                        balance_text = f"應收 **+{format_amount(amount)}** ✅"
                    elif amount < 0:
                        balance_text = f"應付 **-{format_amount(abs(amount))}** ❌"

                title = truncate_text(bill.get("title", "未命名帳單"), 50)
                total = format_amount(settlement.get("total_amount", 0))

                embed.add_field(
                    name=f"{i}. {title}",
                    value=f"{balance_text}\n總金額: {total} | 結算於: {format_datetime(settlement.get('created_at'))}",
                    inline=False,
                )

            if len(settlements) > 10:
                embed.set_footer(text=f"顯示前 10 筆，共 {len(settlements)} 筆記錄")

            await interaction.followup.send(embed=embed)

        except Exception as e:
            await interaction.followup.send(
                embed=create_error_embed(f"查詢結算記錄時發生錯誤: {str(e)}")
            )


class SettlementView(discord.ui.View):
    """結算結果的互動視圖"""

    def __init__(self, settlement_id: str, bill_id: str):
        super().__init__(timeout=300)
        self.settlement_id = settlement_id
        self.bill_id = bill_id

    @discord.ui.button(label="📋 查看帳單", style=discord.ButtonStyle.primary)
    async def view_bill(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ):
        """查看帳單按鈕"""
        await interaction.response.send_message(
            f"請使用 `/查看帳單 {self.bill_id}` 指令查看帳單詳情", ephemeral=True
        )

    @discord.ui.button(label="🔄 刷新結算", style=discord.ButtonStyle.secondary)
    async def refresh(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ):
        """刷新結算按鈕"""
        await interaction.response.send_message(
            "結算結果已確定，無法重新計算。\n如需修改，請刪除項目後重新結算。",
            ephemeral=True,
        )


async def setup(bot: commands.Bot):
    await bot.add_cog(SettlementsCog(bot))
