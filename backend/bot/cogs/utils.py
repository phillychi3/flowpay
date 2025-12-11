from typing import Optional
import discord
from datetime import datetime
from dateutil import tz


def format_amount(cents: int) -> str:
    """
    將分轉換為元並格式化顯示

    Args:
        cents: 金額（分）

    Returns:
        格式化的金額字串，例如: "NT$ 123.45"
    """
    yuan = cents / 100
    return f"NT$ {yuan:,.2f}"


def parse_amount(amount_str: str) -> int:
    """
    解析使用者輸入的金額並轉換為分

    Args:
        amount_str: 金額字串，例如: "123.45" 或 "123"

    Returns:
        金額（分）

    Raises:
        ValueError: 如果格式不正確或金額為負數
    """
    try:
        amount_str = amount_str.replace("NT$", "").replace("$", "").strip()
        yuan = float(amount_str)

        if yuan < 0:
            raise ValueError("金額不能為負數")

        cents = int(yuan * 100)
        return cents
    except ValueError as e:
        if "金額不能為負數" in str(e):
            raise
        raise ValueError("金額格式不正確，請輸入數字（例如: 123.45）")


def format_datetime(dt: datetime) -> str:
    taiwan_tz = tz.gettz("Asia/Taipei")
    dt_taiwan = dt.astimezone(taiwan_tz)

    return dt_taiwan.strftime("%Y-%m-%d %H:%M")


def create_embed(
    title: str,
    description: Optional[str] = None,
    color: discord.Color = discord.Color.blue(),
    **kwargs,
) -> discord.Embed:
    embed = discord.Embed(
        title=title,
        description=description,
        color=color,
        timestamp=datetime.now(),
        **kwargs,
    )
    embed.set_footer(text="FlowPay 分帳系統")
    return embed


def create_error_embed(error_message: str) -> discord.Embed:
    return create_embed(
        title="❌ 錯誤", description=error_message, color=discord.Color.red()
    )


def create_success_embed(message: str) -> discord.Embed:
    return create_embed(
        title="✅ 成功", description=message, color=discord.Color.green()
    )


async def get_or_create_user(discord_user: discord.User, user_service) -> dict:
    user = await user_service.get_user_by_discord_id(str(discord_user.id))

    if not user:
        user = await user_service.create_or_update_user(
            discord_id=str(discord_user.id),
            username=discord_user.name,
            discriminator=discord_user.discriminator,
            avatar=str(discord_user.avatar.url) if discord_user.avatar else None,
        )

    return user


def format_bill_status(status: str) -> str:
    if status == "open":
        return "🟢 進行中"
    elif status == "settled":
        return "🔵 已結算"
    else:
        return "⚪ 未知"


def format_split_method(split_method: str) -> str:
    method_map = {"equal": "平均分攤", "custom": "自訂份數", "ratio": "按比例"}
    return method_map.get(split_method, split_method)


def truncate_text(text: str, max_length: int = 100) -> str:
    if len(text) <= max_length:
        return text
    return text[: max_length - 3] + "..."
