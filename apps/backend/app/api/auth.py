from datetime import timedelta
from typing import Annotated
import logging

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    get_password_hash,
    verify_password,
)
from app.models.registration_request import RegistrationRequest
from app.models.user import User
from app.schemas.registration_request import (
    RegistrationRequestCreate,
    RegistrationRequestResponse,
    RegistrationRequestStatusResponse,
)
from app.schemas.user import Token, UserCreate, UserResponse

router = APIRouter(redirect_slashes=False)
logger = logging.getLogger(__name__)

oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{settings.API_PREFIX}/auth/login")


async def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    payload = decode_token(token)
    if payload is None or payload.get("type") != "access":
        raise credentials_exception

    user_id = payload.get("sub")
    if user_id is None:
        raise credentials_exception

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if user is None:
        raise credentials_exception

    return user


@router.post("/register-request", response_model=RegistrationRequestResponse)
async def register_request(
    request_in: RegistrationRequestCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> RegistrationRequest:
    """Submit a registration request for admin approval."""
    # Check if username exists in users table
    result = await db.execute(select(User).where(User.username == request_in.username))
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Username already registered")

    # Check if email exists in users table
    result = await db.execute(select(User).where(User.email == request_in.email))
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Email already registered")

    # Check if username exists in registration_requests table
    result = await db.execute(
        select(RegistrationRequest).where(RegistrationRequest.username == request_in.username)
    )
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Username already registered")

    # Check if email exists in registration_requests table
    result = await db.execute(
        select(RegistrationRequest).where(RegistrationRequest.email == request_in.email)
    )
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Email already registered")

    # Check if this is the first user - auto-approve as admin
    result = await db.execute(select(User).limit(1))
    is_first_user = result.scalar_one_or_none() is None

    if is_first_user:
        # Auto-create admin user for first registration
        user = User(
            username=request_in.username,
            email=request_in.email,
            password_hash=get_password_hash(request_in.password),
            role="admin",
            status="active",
        )
        db.add(user)
        await db.commit()
        await db.refresh(user)
        # Return a fake registration request to indicate success
        return RegistrationRequest(
            id=user.id,
            username=user.username,
            email=user.email,
            password_hash="",
            status="approved",
            created_at=user.created_at,
            updated_at=user.updated_at,
        )

    # Create registration request
    registration_request = RegistrationRequest(
        username=request_in.username,
        email=request_in.email,
        password_hash=get_password_hash(request_in.password),
        reason=request_in.reason,
    )
    db.add(registration_request)
    await db.commit()
    await db.refresh(registration_request)
    return registration_request


@router.get("/register-request/{request_id}", response_model=RegistrationRequestStatusResponse)
async def get_registration_request_status(
    request_id: str,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> RegistrationRequest:
    """Get the status of a registration request by ID."""
    try:
        uuid_obj = __import__("uuid").UUID(request_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid request ID")

    result = await db.execute(
        select(RegistrationRequest).where(RegistrationRequest.id == uuid_obj)
    )
    registration_request = result.scalar_one_or_none()

    if not registration_request:
        raise HTTPException(status_code=404, detail="Registration request not found")

    return registration_request


@router.post("/register", response_model=UserResponse)
async def register(
    user_in: UserCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> User:
    """Legacy register endpoint - now creates a registration request."""
    # Check if username exists
    result = await db.execute(select(User).where(User.username == user_in.username))
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Username already registered")

    # Check if email exists
    result = await db.execute(select(User).where(User.email == user_in.email))
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Email already registered")

    # Check if this is the first user - make them admin
    result = await db.execute(select(User).limit(1))
    is_first_user = result.scalar_one_or_none() is None
    role = "admin" if is_first_user else user_in.role

    user = User(
        username=user_in.username,
        email=user_in.email,
        password_hash=get_password_hash(user_in.password),
        role=role,
        team_id=user_in.team_id,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user


@router.post("/login", response_model=Token)
async def login(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict:
    logger.info(f"[登录] 用户尝试登录: {form_data.username}")
    
    # 查询用户
    result = await db.execute(select(User).where(User.username == form_data.username))
    user = result.scalar_one_or_none()

    # 调试日志
    if not user:
        logger.warning(f"[登录] 用户不存在: {form_data.username}")
    else:
        logger.info(f"[登录] 找到用户: {user.username}, ID: {user.id}")
        logger.info(f"[登录] 用户状态: {user.status}")
        logger.info(f"[登录] 用户角色: {user.role}")
        logger.debug(f"[登录] 数据库中的密码哈希: {user.password_hash[:50] if user.password_hash else 'None'}...")
        logger.debug(f"[登录] 输入的密码长度: {len(form_data.password)}")
    
    # 验证密码
    if not user:
        logger.warning(f"[登录] 用户不存在，密码验证跳过")
    else:
        logger.info(f"[登录] 开始验证密码")
        password_valid = verify_password(form_data.password, user.password_hash)
        logger.info(f"[登录] 密码验证结果: {password_valid}")
        
        if not password_valid:
            logger.warning(f"[登录] 密码验证失败")
            # 额外的调试信息
            logger.debug(f"[登录] 输入密码: {repr(form_data.password)}")
            logger.debug(f"[登录] 存储的哈希: {repr(user.password_hash)}")

    if not user or not verify_password(form_data.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if user.status != "active":
        logger.warning(f"[登录] 用户状态异常: {user.status}")
        raise HTTPException(status_code=400, detail="Inactive user")

    logger.info(f"[登录] 用户登录成功: {user.username}")
    return {
        "access_token": create_access_token(user.id),
        "refresh_token": create_refresh_token(user.id),
    }


@router.post("/refresh", response_model=Token)
async def refresh_token(
    refresh_token: str,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict:
    payload = decode_token(refresh_token)
    if payload is None or payload.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
        )

    user_id = payload.get("sub")
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if not user or user.status != "active":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid user",
        )

    return {
        "access_token": create_access_token(user.id),
        "refresh_token": create_refresh_token(user.id),
    }


@router.get("/me", response_model=UserResponse)
async def get_me(
    current_user: Annotated[User, Depends(get_current_user)],
) -> User:
    return current_user
