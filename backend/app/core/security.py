import uuid
import bcrypt
from datetime import datetime, timedelta
from typing import Any, Optional, Union
from jose import jwt, JWTError
from app.config import settings


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return bcrypt.checkpw(plain_password.encode('utf-8'), hashed_password.encode('utf-8'))


def get_password_hash(password: str) -> str:
    # Truncate password if > 72 bytes for bcrypt safety
    pwd_bytes = password.encode('utf-8')[:72]
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(pwd_bytes, salt).decode('utf-8')


def create_access_token(subject: Union[str, Any], expires_delta: timedelta = None) -> str:
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)

    to_encode = {"exp": expire, "sub": str(subject), "type": "access"}
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def create_refresh_token(subject: Union[str, Any]) -> tuple[str, str]:
    """
    Yangi refresh token yaratadi.
    Returns: (encoded_token_str, jti) — jti DB da saqlash uchun.
    REFRESH_SECRET_KEY ishlatiladi (SECRET_KEY dan alohida).
    """
    jti = str(uuid.uuid4())  # Unique JWT ID — revoke uchun
    expire = datetime.utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    to_encode = {
        "exp": expire,
        "sub": str(subject),
        "type": "refresh",
        "jti": jti,
    }
    token = jwt.encode(to_encode, settings.REFRESH_SECRET_KEY, algorithm=settings.ALGORITHM)
    return token, jti


def decode_refresh_token(token: str) -> Optional[dict]:
    """
    Refresh tokenni REFRESH_SECRET_KEY bilan decode qiladi.
    Xato bo'lsa None qaytaradi.
    Access tokenni refresh sifatida ishlatishni oldini oladi (type check).
    """
    try:
        payload = jwt.decode(
            token,
            settings.REFRESH_SECRET_KEY,
            algorithms=[settings.ALGORITHM]
        )
        if payload.get("type") != "refresh":
            return None
        return payload
    except JWTError:
        return None
