import discord
from discord.ext import commands
from discord import app_commands
import os
import asyncio
import logging
import coloredlogs
import sys


sys.path.append(os.path.dirname(os.path.dirname(__file__)))

from database import Database
import dotenv

dotenv.load_dotenv()


debug = False

intents = discord.Intents.all()


FORMAT = "[Nothing] %(asctime)s %(levelname)s: %(message)s"
logger = logging.getLogger("nothing")
logging.getLogger("discord").setLevel(logging.DEBUG)
coloredlogs.install(level="INFO")
logger.setLevel(logging.DEBUG)
handler = logging.FileHandler("bot.log", encoding="utf-8")
handler.setFormatter(logging.Formatter(FORMAT))
logger.addHandler(handler)


class trans(app_commands.Translator):
    async def translate(
        self,
        string: app_commands.locale_str,
        lang: discord.Locale,
        _: app_commands.TranslationContext,
    ):
        try:
            # TODO: 翻譯
            text = "netyet"

            return text
        except KeyError:
            return None


class botconfig(commands.AutoShardedBot):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.presencestate = 0

    async def setup_hook(self):
        # 連接資料庫
        try:
            if not Database.is_connected():
                await Database.connect_db()
                logger.info("資料庫連接成功")
            else:
                logger.info("資料庫已由統一啟動器連接")
        except Exception as e:
            logger.error(f"資料庫連接失敗：{e}")
            raise

        # 載入 Cogs
        self.remove_command("help")
        cogs_dir = os.path.join(os.path.dirname(__file__), "cogs")

        for filename in os.listdir(cogs_dir):
            if filename.endswith(".py") and not filename.startswith("_"):
                try:
                    await bot.load_extension(f"cogs.{filename[:-3]}")
                    logger.info(f"加載 Cog {filename[:-3]} 完成")
                except Exception as e:
                    logger.error(f"加載 Cog {filename[:-3]} 失敗：{e}")

        logger.info("全域指令請使用 synctree 指令同步")

    async def on_ready(self):
        logger.info("--------------------------------------------")
        logger.info(f"機器人已上線，機器人名稱：{self.user.name}")  # type: ignore
        logger.info(f"機器人ID：{self.user.id}")  # type: ignore
        logger.info(f"機器人前綴：{self.command_prefix}")
        logger.info(f"是否為測試模式：{debug}")
        logger.info("--------------------------------------------")


bot = botconfig(command_prefix=os.environ.get("prefix", "n."), intents=intents)


tree = bot.tree


async def main():
    logger.info("機器人啟動中")
    if debug:
        token = os.environ.get("DEBUG_TOKEN")
    else:
        token = os.environ.get("BOT_TOKEN")
    if not token:
        logger.error("未設定 BOT_TOKEN 或 DEBUG_TOKEN 環境變數")
        return
    await asyncio.gather(bot.start(token))


if __name__ == "__main__":
    asyncio.run(main())
