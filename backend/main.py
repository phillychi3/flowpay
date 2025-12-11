from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from contextlib import asynccontextmanager
import uvicorn
import logging
from dotenv import load_dotenv

from database import Database
from api import router


load_dotenv()


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """應用生命週期管理"""

    logger.info("🚀 FlowPay API 啟動中...")
    if not Database.is_connected():
        await Database.connect_db()
    else:
        pass
    yield

    logger.info("👋 FlowPay API 關閉中...")


app = FastAPI(
    title="FlowPay API",
    description="Discord 智能分帳系統 API",
    version="0.1.0",
    lifespan=lifespan,
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """處理請求驗證錯誤 (422)"""
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "error": "驗證錯誤",
            "detail": exc.errors(),
            "body": exc.body,
        },
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """處理未捕獲的一般錯誤 (500)"""
    logger.error(f"未處理的錯誤: {exc}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "伺服器內部錯誤",
            "detail": "發生未預期的錯誤，請稍後再試",
        },
    )


app.include_router(router)


@app.get("/")
async def root():
    """根路徑"""
    return {
        "message": "Welcome to FlowPay API",
        "status": "running",
        "version": "0.1.0",
    }


@app.get("/health")
async def health_check():
    """健康檢查"""
    try:
        await Database.client.admin.command("ping")
        return {"status": "healthy", "database": "connected"}
    except Exception as e:
        return {"status": "unhealthy", "database": "disconnected", "error": str(e)}


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
