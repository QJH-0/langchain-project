"""安全工具单元测试"""

import pytest
from datetime import timedelta

from wxai.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    get_password_hash,
    validate_password_strength,
    verify_password,
)


def test_password_hash():
    """测试密码哈希"""
    password = "TestPassword123!"
    hashed = get_password_hash(password)
    assert hashed != password
    assert len(hashed) > 50


def test_password_verification():
    """测试密码验证"""
    password = "TestPassword123!"
    hashed = get_password_hash(password)
    assert verify_password(password, hashed) is True
    assert verify_password("WrongPassword", hashed) is False


def test_password_strength():
    """测试密码强度验证"""
    # 弱密码
    is_valid, message = validate_password_strength("weak")
    assert is_valid is False

    # 缺少大写
    is_valid, message = validate_password_strength("password123!")
    assert is_valid is False

    # 缺少小写
    is_valid, message = validate_password_strength("PASSWORD123!")
    assert is_valid is False

    # 缺少数字
    is_valid, message = validate_password_strength("Password!")
    assert is_valid is False

    # 缺少特殊字符
    is_valid, message = validate_password_strength("Password123")
    assert is_valid is False

    # 强密码
    is_valid, message = validate_password_strength("Password123!")
    assert is_valid is True


def test_access_token_creation():
    """测试访问令牌创建"""
    user_id = "test_user_id"
    token = create_access_token(user_id)
    assert token is not None
    assert isinstance(token, str)


def test_refresh_token_creation():
    """测试刷新令牌创建"""
    user_id = "test_user_id"
    token = create_refresh_token(user_id)
    assert token is not None
    assert isinstance(token, str)


def test_token_decode():
    """测试令牌解码"""
    user_id = "test_user_id"
    token = create_access_token(user_id)
    payload = decode_token(token)
    assert payload is not None
    assert payload["sub"] == user_id
    assert payload["type"] == "access"


def test_access_token_expiration():
    """测试访问令牌过期时间"""
    user_id = "test_user_id"
    expires_delta = timedelta(minutes=30)
    token = create_access_token(user_id, expires_delta)
    payload = decode_token(token)
    assert payload is not None
    assert "exp" in payload


def test_refresh_token_type():
    """测试刷新令牌类型"""
    user_id = "test_user_id"
    token = create_refresh_token(user_id)
    payload = decode_token(token)
    assert payload is not None
    assert payload["type"] == "refresh"
