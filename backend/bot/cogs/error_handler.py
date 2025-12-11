import discord
from discord import app_commands
from discord.ext import commands
import logging
import traceback

from .utils import create_error_embed

logger = logging.getLogger("nothing")


class ErrorHandlerCog(commands.Cog, name="錯誤處理"):
    """統一錯誤處理"""

    def __init__(self, bot: commands.Bot):
        self.bot = bot
        bot.tree.on_error = self.on_app_command_error

    async def on_app_command_error(
        self, interaction: discord.Interaction, error: app_commands.AppCommandError
    ):
        """處理 App Command 錯誤"""

        logger.error(
            f"Command error in {interaction.command.name if interaction.command else 'unknown'}: {error}"
        )
        logger.error(traceback.format_exc())

        if isinstance(error, app_commands.CommandOnCooldown):
            embed = create_error_embed(
                f"指令冷卻中，請等待 {error.retry_after:.1f} 秒後再試"
            )

        elif isinstance(error, app_commands.MissingPermissions):
            embed = create_error_embed(
                f"你沒有權限使用此指令\n"
                f"需要權限: {', '.join(error.missing_permissions)}"
            )

        elif isinstance(error, app_commands.BotMissingPermissions):
            embed = create_error_embed(
                f"機器人缺少必要權限\n需要權限: {', '.join(error.missing_permissions)}"
            )

        elif isinstance(error, app_commands.CommandNotFound):
            embed = create_error_embed("找不到此指令")

        elif isinstance(error, app_commands.CheckFailure):
            embed = create_error_embed("你無法使用此指令")

        elif isinstance(error, app_commands.TransformerError):
            embed = create_error_embed(
                f"參數格式錯誤: {error.value}\n請檢查輸入格式是否正確"
            )

        elif isinstance(error, app_commands.CommandInvokeError):
            original_error = error.original

            if isinstance(original_error, ValueError):
                embed = create_error_embed(f"參數錯誤: {str(original_error)}")
            elif isinstance(original_error, KeyError):
                embed = create_error_embed("找不到相關資料，請檢查 ID 是否正確")
            elif isinstance(original_error, PermissionError):
                embed = create_error_embed("權限不足")
            else:
                embed = create_error_embed(
                    f"執行指令時發生錯誤\n"
                    f"錯誤類型: {type(original_error).__name__}\n"
                    f"錯誤訊息: {str(original_error)}"
                )

        else:
            embed = create_error_embed(
                f"發生未知錯誤\n"
                f"錯誤類型: {type(error).__name__}\n"
                f"錯誤訊息: {str(error)}"
            )

        try:
            if interaction.response.is_done():
                await interaction.followup.send(embed=embed, ephemeral=True)
            else:
                await interaction.response.send_message(embed=embed, ephemeral=True)
        except Exception as e:
            logger.error(f"Failed to send error message: {e}")


async def setup(bot: commands.Bot):
    await bot.add_cog(ErrorHandlerCog(bot))
