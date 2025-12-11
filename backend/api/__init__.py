from fastapi import APIRouter
from . import auth
from . import bills
from . import items
from . import users
from . import settlements
from . import discord
from . import bot
from . import ocr

router = APIRouter(prefix="/api/v1", tags=["api"])
router.include_router(auth.router)
router.include_router(bills.router)
router.include_router(items.router)
router.include_router(users.router)
router.include_router(settlements.router)
router.include_router(discord.router)
router.include_router(bot.router, prefix="/bot", tags=["Bot"])
router.include_router(ocr.router)
