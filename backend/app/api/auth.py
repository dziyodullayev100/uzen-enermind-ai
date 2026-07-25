import logging
from datetime import datetime

from fastapi import APIRouter, BackgroundTasks, Cookie, Depends, HTTPException, Response, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.core.deps import get_db, get_current_user
from app.core.security import (
    verify_password,
    get_password_hash,
    create_access_token,
    create_refresh_token,
    decode_refresh_token,
)
from app.models.user import User
from app.models.refresh_token import RefreshToken
from app.schemas.user import UserCreate, UserOut, Token, RefreshResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["Auth"])


# ---------------------------------------------------------------------------
# Cleanup helper — background da ishlaydi, xato bo'lsa login bloklanmaydi
# ---------------------------------------------------------------------------

def _cleanup_expired_tokens(db: Session) -> None:
    """
    Muddati o'tgan refresh tokenlarni DB dan o'chiradi.
    Bu funksiya BackgroundTask sifatida login response QAYTARILGANDAN SO'NG
    ishlaydi — xato bo'lsa foydalanuvchi login qilgan bo'ladi.
    """
    try:
        deleted = db.query(RefreshToken).filter(
            RefreshToken.expires_at < datetime.utcnow()
        ).delete(synchronize_session=False)
        db.commit()
        if deleted:
            logger.info(f"Cleanup: {deleted} ta muddati o'tgan refresh token o'chirildi.")
    except Exception as exc:
        db.rollback()
        logger.warning(f"Refresh token cleanup xatosi (non-critical): {exc}")


# ---------------------------------------------------------------------------
# POST /auth/register
# ---------------------------------------------------------------------------

@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(user_in: UserCreate, db: Session = Depends(get_db)):
    existing_user = db.query(User).filter(User.email == user_in.email).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="Ushbu email bilan foydalanuvchi allaqachon mavjud")

    user = User(
        email=user_in.email,
        hashed_password=get_password_hash(user_in.password),
        full_name=user_in.full_name,
        role=user_in.role or "user"
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


from fastapi import APIRouter, Depends, HTTPException, status, Response, BackgroundTasks, Request
from app.core.rate_limit import limiter

# ---------------------------------------------------------------------------
# POST /auth/login (Rate Limited: Max 5 attempts / minute)
# ---------------------------------------------------------------------------

@router.post("/login", response_model=Token)
@limiter.limit("5/minute")
def login(
    request: Request,
    response: Response,
    background_tasks: BackgroundTasks,
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.email == form_data.username).first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=400, detail="Email yoki parol noto'g'ri")

    # Access token (short-lived)
    access_token = create_access_token(subject=user.id)

    # Refresh token (long-lived) + DB ga saqlash
    refresh_token_str, jti = create_refresh_token(subject=user.id)
    from app.config import settings
    from datetime import timedelta
    expires_at = datetime.utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)

    db_token = RefreshToken(jti=jti, user_id=user.id, expires_at=expires_at)
    db.add(db_token)
    db.commit()

    # HttpOnly cookie — JS o'qiy olmaydi
    import os
    is_production = settings.ENVIRONMENT.lower() == "production" or os.getenv("APP_ENV", "dev") == "production"
    response.set_cookie(
        key="refresh_token",
        value=refresh_token_str,
        httponly=True,
        secure=is_production,   # dev: False (localhost), prod: True (HTTPS)
        samesite="strict",
        max_age=60 * 60 * 24 * settings.REFRESH_TOKEN_EXPIRE_DAYS,
        path="/api/auth",       # Minimal exposure
    )

    # Muddati o'tgan tokenlarni background da tozalash (login bloklanmaydi)
    background_tasks.add_task(_cleanup_expired_tokens, db)

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": user,
    }


# ---------------------------------------------------------------------------
# POST /auth/refresh
# ---------------------------------------------------------------------------

@router.post("/refresh", response_model=RefreshResponse)
def refresh_access_token(
    response: Response,
    background_tasks: BackgroundTasks,
    refresh_token: str = Cookie(default=None),
    db: Session = Depends(get_db),
):
    """
    HttpOnly cookie dagi refresh_token bilan yangi access_token beradi.
    Token Rotation: eski refresh revoke qilinib, yangi beriladi.
    """
    credentials_exc = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Refresh token yaroqsiz yoki muddati o'tgan. Qayta login qiling.",
    )

    if not refresh_token:
        raise credentials_exc

    # Decode va type tekshiruvi
    payload = decode_refresh_token(refresh_token)
    if not payload:
        raise credentials_exc

    jti = payload.get("jti")
    user_id = payload.get("sub")

    if not jti or not user_id:
        raise credentials_exc

    # DB dan tekshirish: mavjud va revoke qilinmagan bo'lishi kerak
    db_token = db.query(RefreshToken).filter(
        RefreshToken.jti == jti,
        RefreshToken.revoked == False,  # noqa: E712
        RefreshToken.expires_at > datetime.utcnow(),
    ).first()

    if not db_token:
        # Ehtimol o'g'irlangan token qayta ishlatilmoqda — barcha tokenlarni revoke qil
        db.query(RefreshToken).filter(
            RefreshToken.user_id == int(user_id),
        ).update({"revoked": True})
        db.commit()
        raise credentials_exc

    user = db.query(User).filter(User.id == int(user_id)).first()
    if not user:
        raise credentials_exc

    # Token Rotation: eskisini revoke qil, yangi chiqar
    db_token.revoked = True
    db.commit()

    new_access = create_access_token(subject=user.id)
    new_refresh_str, new_jti = create_refresh_token(subject=user.id)

    from app.config import settings
    from datetime import timedelta
    new_expires_at = datetime.utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)

    new_db_token = RefreshToken(jti=new_jti, user_id=user.id, expires_at=new_expires_at)
    db.add(new_db_token)
    db.commit()

    import os
    is_production = settings.ENVIRONMENT.lower() == "production" or os.getenv("APP_ENV", "dev") == "production"
    response.set_cookie(
        key="refresh_token",
        value=new_refresh_str,
        httponly=True,
        secure=is_production,
        samesite="strict",
        max_age=60 * 60 * 24 * settings.REFRESH_TOKEN_EXPIRE_DAYS,
        path="/api/auth",
    )

    background_tasks.add_task(_cleanup_expired_tokens, db)

    return {"access_token": new_access, "token_type": "bearer"}


# ---------------------------------------------------------------------------
# POST /auth/logout
# ---------------------------------------------------------------------------

@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    response: Response,
    refresh_token: str = Cookie(default=None),
    db: Session = Depends(get_db),
):
    """
    Refresh tokenni DB da revoke qiladi va cookie ni o'chiradi.
    Token topilmasa ham 204 qaytaradi (idempotent).
    """
    if refresh_token:
        payload = decode_refresh_token(refresh_token)
        if payload and payload.get("jti"):
            db.query(RefreshToken).filter(
                RefreshToken.jti == payload["jti"]
            ).update({"revoked": True})
            db.commit()

    # Cookie ni o'chirish
    import os
    is_production = os.getenv("APP_ENV", "dev") == "production"
    response.delete_cookie(
        key="refresh_token",
        httponly=True,
        secure=is_production,
        samesite="strict",
        path="/api/auth",
    )


# ---------------------------------------------------------------------------
# GET /auth/me
# ---------------------------------------------------------------------------

@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    return current_user
