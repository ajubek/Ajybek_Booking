from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from mysite.api.auth import check_access, get_current_user, hash_password, require_roles, save_user
from mysite.database.db import get_db
from mysite.database.model import UserProfile, UserRole
from mysite.database.schema import UserCreate, UserOut, UserUpdate

user_router = APIRouter(prefix="/users", tags=["Users"])


def get_user_or_404(user_id: int, db: Session) -> UserProfile:
    user = db.get(UserProfile, user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return user


@user_router.get("/", response_model=List[UserOut])
def list_users(db: Session = Depends(get_db), current_user: UserProfile = Depends(require_roles(UserRole.admin))):
    return db.query(UserProfile).all()


@user_router.post("/", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def create_user(
    user_data: UserCreate,
    db: Session = Depends(get_db),
    current_user: UserProfile = Depends(require_roles(UserRole.admin)),
):
    return save_user(db, user_data)


@user_router.get("/{user_id}/", response_model=UserOut)
def detail_user(user_id: int, db: Session = Depends(get_db), current_user: UserProfile = Depends(get_current_user)):
    check_access(user_id, current_user)
    return get_user_or_404(user_id, db)


@user_router.put("/{user_id}/", response_model=UserOut)
def update_user(
    user_id: int,
    user_data: UserUpdate,
    db: Session = Depends(get_db),
    current_user: UserProfile = Depends(get_current_user),
):
    check_access(user_id, current_user)
    user = get_user_or_404(user_id, db)

    data = user_data.model_dump(exclude_none=True)
    if "password" in data:
        user.hashed_password = hash_password(data.pop("password"))

    for field, value in data.items():
        setattr(user, field, value)

    db.commit()
    db.refresh(user)
    return user


@user_router.delete("/{user_id}/")
def delete_user(user_id: int, db: Session = Depends(get_db), current_user: UserProfile = Depends(get_current_user)):
    check_access(user_id, current_user)
    db.delete(get_user_or_404(user_id, db))
    db.commit()
    return {"message": "User deleted"}