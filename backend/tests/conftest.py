"""
pytest 配置和共用 fixtures
"""

import pytest
from unittest.mock import AsyncMock, MagicMock
from bson import ObjectId
from datetime import datetime


@pytest.fixture
def sample_bill_data():
    """範例帳單資料"""
    return {
        "_id": ObjectId("507f1f77bcf86cd799439011"),
        "title": "週末聚餐",
        "description": "朋友聚會吃飯",
        "creator_id": "123456789012345678",
        "participants": ["123456789012345678", "987654321098765432"],
        "total_amount": 0,
        "status": "open",
        "guild_id": "111222333444555666",
        "channel_id": "777888999000111222",
        "created_at": datetime.now(),
        "updated_at": datetime.now(),
    }


@pytest.fixture
def sample_item_data():
    """範例項目資料"""
    return {
        "_id": ObjectId("507f1f77bcf86cd799439012"),
        "bill_id": ObjectId("507f1f77bcf86cd799439011"),
        "name": "午餐",
        "amount": 15000,
        "payer_id": "123456789012345678",
        "split_method": "equal",
        "participants": [
            {"user_id": "123456789012345678", "shares": 1.0},
            {"user_id": "987654321098765432", "shares": 1.0},
        ],
        "description": "公司聚餐",
        "created_at": datetime.now(),
        "updated_at": datetime.now(),
    }


@pytest.fixture
def sample_user_data():
    """範例使用者資料"""
    return {
        "_id": ObjectId("507f1f77bcf86cd799439013"),
        "discord_id": "123456789012345678",
        "username": "testuser",
        "discriminator": "1234",
        "avatar": "avatar_hash",
        "email": "test@example.com",
        "created_at": datetime.now(),
        "updated_at": datetime.now(),
    }


@pytest.fixture
def sample_settlement_data():
    """範例結算資料"""
    return {
        "_id": ObjectId("507f1f77bcf86cd799439014"),
        "bill_id": ObjectId("507f1f77bcf86cd799439011"),
        "balances": [
            {
                "user_id": "123456789012345678",
                "paid": 15000,
                "should_pay": 7500,
                "balance": 7500,
            },
            {
                "user_id": "987654321098765432",
                "paid": 0,
                "should_pay": 7500,
                "balance": -7500,
            },
        ],
        "transactions": [
            {
                "from_user_id": "987654321098765432",
                "to_user_id": "123456789012345678",
                "amount": 7500,
            }
        ],
        "created_at": datetime.now(),
        "updated_at": datetime.now(),
    }


@pytest.fixture
def mock_bills_collection(mocker):
    """Mock Bills Collection"""
    mock = mocker.AsyncMock()
    mock.insert_one = mocker.AsyncMock()
    mock.find_one = mocker.AsyncMock()
    mock.update_one = mocker.AsyncMock()
    mock.delete_one = mocker.AsyncMock()
    mock.delete_many = mocker.AsyncMock()

    # Mock find() 返回對象
    mock_find = MagicMock()
    mock_find.skip = MagicMock(return_value=mock_find)
    mock_find.limit = MagicMock(return_value=mock_find)
    mock_find.to_list = mocker.AsyncMock(return_value=[])
    mock.find = MagicMock(return_value=mock_find)

    return mock


@pytest.fixture
def mock_items_collection(mocker):
    """Mock Items Collection"""
    mock = mocker.AsyncMock()
    mock.insert_one = mocker.AsyncMock()
    mock.find_one = mocker.AsyncMock()
    mock.update_one = mocker.AsyncMock()
    mock.delete_one = mocker.AsyncMock()
    mock.delete_many = mocker.AsyncMock()

    # Mock find() 返回對象
    mock_find = MagicMock()
    mock_find.skip = MagicMock(return_value=mock_find)
    mock_find.limit = MagicMock(return_value=mock_find)
    mock_find.to_list = mocker.AsyncMock(return_value=[])
    mock.find = MagicMock(return_value=mock_find)

    # Mock aggregate() 返回對象
    mock_aggregate = MagicMock()
    mock_aggregate.to_list = mocker.AsyncMock(return_value=[])
    mock.aggregate = MagicMock(return_value=mock_aggregate)

    return mock


@pytest.fixture
def mock_users_collection(mocker):
    """Mock Users Collection"""
    mock = mocker.AsyncMock()
    mock.insert_one = mocker.AsyncMock()
    mock.find_one = mocker.AsyncMock()
    mock.update_one = mocker.AsyncMock()
    mock.delete_one = mocker.AsyncMock()

    # Mock find() 返回對象
    mock_find = MagicMock()
    mock_find.skip = MagicMock(return_value=mock_find)
    mock_find.limit = MagicMock(return_value=mock_find)
    mock_find.to_list = mocker.AsyncMock(return_value=[])
    mock.find = MagicMock(return_value=mock_find)

    return mock


@pytest.fixture
def mock_settlements_collection(mocker):
    """Mock Settlements Collection"""
    mock = mocker.AsyncMock()
    mock.insert_one = mocker.AsyncMock()
    mock.find_one = mocker.AsyncMock()
    mock.update_one = mocker.AsyncMock()
    mock.delete_one = mocker.AsyncMock()

    return mock
