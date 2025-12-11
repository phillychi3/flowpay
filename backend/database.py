from pymongo import AsyncMongoClient
from typing import Optional
import os
import logging
import dns.resolver

dns.resolver.default_resolver = dns.resolver.Resolver(configure=False)
dns.resolver.default_resolver.nameservers = ["8.8.8.8"]

logger = logging.getLogger(__name__)


class Database:
    client: Optional[AsyncMongoClient] = None
    db_name: str = os.getenv("DATABASE_NAME", "flowpay")

    @classmethod
    def is_connected(cls) -> bool:
        """檢查資料庫是否已連接"""
        return cls.client is not None

    @classmethod
    async def connect_db(cls):
        """建立資料庫連接"""
        if cls.is_connected():
            logger.info("資料庫已連接，跳過重複連接")
            return

        mongodb_url = os.getenv("MONGODB_URL")
        try:
            cls.client = AsyncMongoClient(mongodb_url)
            # 測試連接
            await cls.client.admin.command("ping")
            logger.info("✅ 已連接到 MongoDB")
        except Exception as e:
            logger.error(f"❌ MongoDB 連接失敗: {e}")
            raise

    @classmethod
    async def close_db(cls):
        """關閉資料庫連接"""
        if cls.client:
            await cls.client.close()
            cls.client = None
            logger.info("❌ MongoDB 連接已關閉")

    @classmethod
    def get_database(cls):
        """獲取資料庫實例"""
        if cls.client is None:
            raise Exception("資料庫未連接,請先調用 connect_db()")
        return cls.client[cls.db_name]

    @classmethod
    def get_collection(cls, collection_name: str):
        """獲取集合"""
        db = cls.get_database()
        return db[collection_name]


COLLECTION_USERS = "users"
COLLECTION_BILLS = "bills"
COLLECTION_ITEMS = "items"
COLLECTION_SETTLEMENTS = "settlements"


def get_users_collection():
    return Database.get_collection(COLLECTION_USERS)


def get_bills_collection():
    return Database.get_collection(COLLECTION_BILLS)


def get_items_collection():
    return Database.get_collection(COLLECTION_ITEMS)


def get_settlements_collection():
    return Database.get_collection(COLLECTION_SETTLEMENTS)
