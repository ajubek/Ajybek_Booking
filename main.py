from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from mysite.admin.setup import setup_admin
from mysite.api.auth import auth_router, hash_password
from mysite.api.booking import booking_router
from mysite.api.menu import category_router, item_router
from mysite.api.restaurant import restaurant_router
from mysite.api.review import review_router
from mysite.api.table import table_router
from mysite.api.user import user_router
from mysite.config import CORS_ORIGINS, FIRST_ADMIN_EMAIL, FIRST_ADMIN_PASSWORD
from mysite.database.db import SessionLocal
from mysite.database.model import UserProfile, UserRole


def create_first_admin():
    if not FIRST_ADMIN_EMAIL or not FIRST_ADMIN_PASSWORD:
        return

    db = SessionLocal()
    try:
        email = FIRST_ADMIN_EMAIL.lower()
        if db.query(UserProfile).filter(UserProfile.email == email).first() is None:
            db.add(
                UserProfile(
                    full_name="Platform Admin",
                    email=email,
                    hashed_password=hash_password(FIRST_ADMIN_PASSWORD),
                    role=UserRole.admin,
                )
            )
            db.commit()
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_first_admin()
    yield


app = FastAPI(title="AJYBEK Booking", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(user_router)
app.include_router(restaurant_router)
app.include_router(table_router)
app.include_router(category_router)
app.include_router(item_router)
app.include_router(booking_router)
app.include_router(review_router)

setup_admin(app)

app.mount("/", StaticFiles(directory="frontend", html=True), name="frontend")


if __name__ == "__main__":
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
