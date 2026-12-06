from datetime import datetime, timedelta, timezone
from typing import Optional

import bcrypt
import jwt
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from mysite.config import ACCESS_TOKEN_EXPIRE_MINUTES, ALGORITHM, SECRET_KEY
from mysite.database.db import get_db
from mysite.database.model import UserProfile, UserRole
from mysite.database.schema import Token, UserLogin, UserRegister

auth_router = APIRouter(prefix="/auth", tags=["Auth"])
bearer_scheme = HTTPBearer()


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, hashed_password: str) -> bool:
    return bcrypt.checkpw(password.encode(), hashed_password.encode())


def create_access_token(user_id: int, role: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    return jwt.encode({"sub": str(user_id), "role": role, "exp": expire}, SECRET_KEY, algorithm=ALGORITHM)


def decode_token(token: str) -> Optional[dict]:
    try:
        return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except jwt.PyJWTError:
        return None


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> UserProfile:
    payload = decode_token(credentials.credentials)
    user = db.get(UserProfile, int(payload["sub"])) if payload else None
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")
    return user


def require_roles(*roles: UserRole):
    def role_checker(current_user: UserProfile = Depends(get_current_user)) -> UserProfile:
        if current_user.role not in roles:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
        return current_user

    return role_checker


def check_access(owner_id: int, user: UserProfile):
    if user.role != UserRole.admin and owner_id != user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")


def save_user(db: Session, user_data) -> UserProfile:
    email = user_data.email.lower()
    if db.query(UserProfile).filter(UserProfile.email == email).first():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered")

    user = UserProfile(
        full_name=user_data.full_name,
        email=email,
        phone=user_data.phone,
        hashed_password=hash_password(user_data.password),
        role=UserRole(user_data.role),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def token_response(user: UserProfile) -> dict:
    return {"access_token": create_access_token(user.id, user.role.value), "token_type": "bearer", "user": user}


@auth_router.post("/register/", response_model=Token, status_code=status.HTTP_201_CREATED)
def register(user_data: UserRegister, db: Session = Depends(get_db)):
    return token_response(save_user(db, user_data))


@auth_router.post("/login/", response_model=Token)
def login(login_data: UserLogin, db: Session = Depends(get_db)):
    user = db.query(UserProfile).filter(UserProfile.email == login_data.email.lower()).first()
    if user is None or not verify_password(login_data.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Incorrect email or password")
    return token_response(user)