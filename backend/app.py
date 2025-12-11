import asyncio
import logging
import os
import sys
import signal


from dotenv import load_dotenv

load_dotenv()


shutdown_event = asyncio.Event()


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler("logs/app.log", encoding="utf-8"),
    ],
)

logger = logging.getLogger("app")


def setup_signal_handlers(loop):
    """設定信號處理器（Windows 和 Unix 兼容）"""
    import platform

    def handle_signal():
        logger.info("🛑 接收到關閉信號")
        loop.call_soon_threadsafe(shutdown_event.set)

    if platform.system() == "Windows":
        signal.signal(signal.SIGINT, lambda _s, _f: handle_signal())
        signal.signal(signal.SIGTERM, lambda _s, _f: handle_signal())
        signal.signal(signal.SIGBREAK, lambda _s, _f: handle_signal())
    else:
        for sig in (signal.SIGINT, signal.SIGTERM):
            loop.add_signal_handler(sig, handle_signal)


async def init_database():
    """初始化資料庫連線"""
    from database import Database

    logger.info("初始化資料庫連線...")
    try:
        await Database.connect_db()
        logger.info("✅ 資料庫連線成功")
    except Exception as e:
        logger.error(f"❌ 資料庫連線失敗: {e}")
        raise


async def close_database():
    """關閉資料庫連線"""
    from database import Database

    logger.info("關閉資料庫連線...")
    try:
        await Database.close_db()
        logger.info("✅ 資料庫已關閉")
    except Exception as e:
        logger.error(f"關閉資料庫時發生錯誤: {e}")


async def run_fastapi(shutdown_event: asyncio.Event, bot=None):
    """啟動 FastAPI 伺服器

    Args:
        shutdown_event: 關閉事件
        bot: Discord Bot 實例 (可選,用於 /bot/guilds API)
    """
    import uvicorn
    from main import app

    fastapi_logger = logging.getLogger("fastapi")

    # 將 Bot 實例儲存到 app state,供 API 存取
    if bot:
        app.state.bot = bot
        fastapi_logger.info("✅ Bot 實例已註冊到 FastAPI app state")

    config = uvicorn.Config(app, host="0.0.0.0", port=8000, log_level="info")
    server = uvicorn.Server(config)

    async def monitor_shutdown():
        await shutdown_event.wait()
        fastapi_logger.info("接收到關閉信號")
        server.should_exit = True

    try:
        shutdown_task = asyncio.create_task(monitor_shutdown())
        await server.serve()

        # Uvicorn 收到信號後通知其他服務
        if not shutdown_event.is_set():
            shutdown_event.set()

    except asyncio.CancelledError:
        server.should_exit = True
    finally:
        if "shutdown_task" in locals() and not shutdown_task.done():
            shutdown_task.cancel()
        fastapi_logger.info("已關閉")


async def run_discord_bot(shutdown_event: asyncio.Event):
    """啟動 Discord Bot

    Returns:
        Discord Bot 實例
    """
    import sys
    import os

    bot_dir = os.path.join(os.path.dirname(__file__), "bot")
    sys.path.insert(0, bot_dir)

    from bot import bot

    bot_logger = logging.getLogger("discord")

    debug = os.getenv("DEBUG", "false").lower() == "true"
    token = os.getenv("DEBUG_TOKEN") if debug else os.getenv("BOT_TOKEN")

    if not token:
        raise ValueError("Bot token 未設定（環境變數 'BOT_TOKEN' 或 'DEBUG_TOKEN'）")

    async def monitor_shutdown():
        await shutdown_event.wait()
        bot_logger.info("接收到關閉信號")
        await bot.close()

    try:
        asyncio.create_task(monitor_shutdown())
        await bot.start(token)
    finally:
        if not bot.is_closed():
            await bot.close()
        bot_logger.info("已關閉")


async def main():
    """主程序入口"""
    logger.info("=" * 50)
    logger.info("FlowPay 統一啟動器")
    logger.info("=" * 50)

    loop = asyncio.get_running_loop()
    setup_signal_handlers(loop)

    try:
        await init_database()
    except Exception:
        logger.error("資料庫初始化失敗")
        sys.exit(1)

    run_mode = os.getenv("RUN_MODE", "all").lower()
    logger.info(f"運行模式: {run_mode}")

    # 如果需要啟動 Bot,先導入 bot 實例
    bot_instance = None
    if run_mode in ("all", "bot"):
        bot_dir = os.path.join(os.path.dirname(__file__), "bot")
        if bot_dir not in sys.path:
            sys.path.insert(0, bot_dir)
        from bot import bot as bot_instance

        logger.info("✅ Bot 實例已載入")

    # 創建服務任務
    tasks = []
    if run_mode in ("all", "api"):
        tasks.append(asyncio.create_task(run_fastapi(shutdown_event, bot_instance)))
    if run_mode in ("all", "bot"):
        tasks.append(asyncio.create_task(run_discord_bot(shutdown_event)))

    if not tasks:
        logger.error(f"無效的運行模式: {run_mode}")
        return

    try:
        await asyncio.gather(*tasks, return_exceptions=True)
    finally:
        if not shutdown_event.is_set():
            shutdown_event.set()

        logger.info("等待服務關閉...")
        done, pending = await asyncio.wait(tasks, timeout=5.0)

        if pending:
            logger.warning(f"強制取消 {len(pending)} 個未完成的服務")
            for task in pending:
                task.cancel()
            await asyncio.gather(*pending, return_exceptions=True)

        await close_database()
        logger.info("已完全關閉")


if __name__ == "__main__":
    os.makedirs("logs", exist_ok=True)

    # 運行主程序
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("程序已退出")
    except Exception as e:
        logger.error(f"啟動時發生致命錯誤: {e}", exc_info=True)
        sys.exit(1)
