import os
import secrets

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import create_access_token, hash_password, verify_password
from app.db.models import User
from app.db.session import get_db
from app.schemas.auth import RegisterRequest, TokenResponse, UserResponse

router = APIRouter(prefix="/auth", tags=["authentication"])
DEMO_EMAIL = "demo@edumate.ai"


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    email = payload.email.lower()
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An account with this email already exists")
    user = User(email=email, full_name=payload.full_name.strip(), password_hash=hash_password(payload.password))
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.post("/login", response_model=TokenResponse)
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == form.username.lower()).first()
    if user is None or not verify_password(form.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return TokenResponse(access_token=create_access_token(user.email), user=user)


@router.post("/anonymous-session", response_model=TokenResponse)
def anonymous_session(request: Request, db: Session = Depends(get_db)):
    settings = get_settings()
    client_host = request.client.host if request.client else ""
    is_local_client = client_host in {"127.0.0.1", "::1"} or settings.environment.lower() == "test"
    internal_key = os.getenv("STREAMLIT_INTERNAL_API_KEY", "")
    supplied_key = request.headers.get("X-Streamlit-Internal-Key", "")
    is_internal_client = bool(internal_key) and secrets.compare_digest(supplied_key, internal_key)
    if (
        not settings.demo_login_enabled
        or (settings.environment.lower() == "production" and not is_internal_client)
        or not (is_local_client or is_internal_client)
    ):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Anonymous session is unavailable")

    user = User(
        email=f"guest-{secrets.token_urlsafe(24)}@sessions.edumate.ai",
        full_name="Srija",
        password_hash=hash_password(secrets.token_urlsafe(32)),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return TokenResponse(access_token=create_access_token(user.email), user=user)


@router.post("/demo-session", response_model=TokenResponse)
def demo_session(request: Request, db: Session = Depends(get_db)):
    settings = get_settings()
    client_host = request.client.host if request.client else ""
    is_local_client = client_host in {"127.0.0.1", "::1"} or settings.environment.lower() == "test"
    if (
        not settings.demo_login_enabled
        or settings.environment.lower() == "production"
        or not is_local_client
    ):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Demo session is unavailable")

    user = db.query(User).filter(User.email == DEMO_EMAIL).first()
    if user is None:
        user = User(
            email=DEMO_EMAIL,
            full_name="Demo Student",
            password_hash=hash_password(secrets.token_urlsafe(32)),
        )
        db.add(user)
        db.commit()
        db.refresh(user)
    return TokenResponse(access_token=create_access_token(user.email), user=user)
