from fastapi import FastAPI
from sqladmin import Admin
from sqladmin.authentication import AuthenticationBackend
from starlette.requests import Request

from mysite.admin.views import (
    BookingAdmin,
    MenuCategoryAdmin,
    MenuItemAdmin,
    RestaurantAdmin,
    ReviewAdmin,
    TableAdmin,
    UserAdmin,
)
from mysite.api.auth import create_access_token, decode_token, verify_password
from mysite.config import SECRET_KEY
from mysite.database.db import SessionLocal, engine
from mysite.database.model import UserProfile, UserRole


class AdminAuth(AuthenticationBackend):
    async def login(self, request: Request) -> bool:
        form = await request.form()
        email = str(form.get("username", "")).lower()
        password = str(form.get("password", ""))

        db = SessionLocal()
        try:
            user = db.query(UserProfile).filter(UserProfile.email == email).first()
        finally:
            db.close()

        if user is None or user.role != UserRole.admin or not verify_password(password, user.hashed_password):
            return False

        request.session.update({"token": create_access_token(user.id, user.role.value)})
        return True

    async def logout(self, request: Request) -> bool:
        request.session.clear()
        return True

    async def authenticate(self, request: Request) -> bool:
        payload = decode_token(request.session.get("token", ""))
        return payload is not None and payload.get("role") == UserRole.admin.value


def setup_admin(app: FastAPI):
    admin = Admin(app, engine, authentication_backend=AdminAuth(secret_key=SECRET_KEY), title="AJYBEK Admin")

    admin.add_view(UserAdmin)
    admin.add_view(RestaurantAdmin)
    admin.add_view(TableAdmin)
    admin.add_view(MenuCategoryAdmin)
    admin.add_view(MenuItemAdmin)
    admin.add_view(BookingAdmin)
    admin.add_view(ReviewAdmin)