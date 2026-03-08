from datetime import datetime, timedelta
from typing import Any, Optional
import logging

import bcrypt
from jose import jwt

from app.core.config import settings

logger = logging.getLogger(__name__)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    验证明文密码与哈希密码是否匹配
    
    Args:
        plain_password: 用户输入的明文密码
        hashed_password: 数据库中存储的哈希密码
        
    Returns:
        bool: 密码是否匹配
    """
    try:
        # 日志：输入参数
        logger.debug(f"[密码验证] 开始验证密码")
        logger.debug(f"[密码验证] 明文密码长度: {len(plain_password)}")
        logger.debug(f"[密码验证] 明文密码类型: {type(plain_password)}")
        logger.debug(f"[密码验证] 哈希密码长度: {len(hashed_password) if hashed_password else 0}")
        logger.debug(f"[密码验证] 哈希密码类型: {type(hashed_password)}")
        logger.debug(f"[密码验证] 哈希密码前缀: {hashed_password[:20] if hashed_password and len(hashed_password) > 20 else hashed_password}")
        
        # 编码密码
        plain_bytes = plain_password.encode('utf-8')
        hashed_bytes = hashed_password.encode('utf-8') if isinstance(hashed_password, str) else hashed_password
        
        logger.debug(f"[密码验证] 明文字节长度: {len(plain_bytes)}")
        logger.debug(f"[密码验证] 哈希字节长度: {len(hashed_bytes)}")
        logger.debug(f"[密码验证] 哈希字节前缀: {hashed_bytes[:20]}")
        
        # 验证密码
        result = bcrypt.checkpw(plain_bytes, hashed_bytes)
        
        logger.debug(f"[密码验证] 验证结果: {result}")
        
        return result
    except Exception as e:
        logger.error(f"[密码验证] 验证过程中发生异常: {type(e).__name__}: {str(e)}")
        logger.error(f"[密码验证] 明文密码: {repr(plain_password)}")
        logger.error(f"[密码验证] 哈希密码: {repr(hashed_password)}")
        import traceback
        logger.error(f"[密码验证] 异常堆栈:\n{traceback.format_exc()}")
        return False


def get_password_hash(password: str) -> str:
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password.encode('utf-8'), salt)
    return hashed.decode('utf-8')


def create_access_token(subject: str | Any, expires_delta: Optional[timedelta] = None) -> str:
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES)

    to_encode = {"exp": expire, "sub": str(subject), "type": "access"}
    encoded_jwt = jwt.encode(to_encode, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    return encoded_jwt


def create_refresh_token(subject: str | Any) -> str:
    expire = datetime.utcnow() + timedelta(days=settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS)
    to_encode = {"exp": expire, "sub": str(subject), "type": "refresh"}
    encoded_jwt = jwt.encode(to_encode, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    return encoded_jwt


def decode_token(token: str) -> Optional[dict]:
    try:
        payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
        return payload
    except jwt.JWTError:
        return None
