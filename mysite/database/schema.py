from datetime import datetime, time
from typing import List, Literal, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from mysite.database.model import BookingStatus, UserRole


class UserRegister(BaseModel):
    full_name: str
    email: EmailStr
    phone: Optional[str] = None
    password: str = Field(min_length=6, max_length=72)
    role: Literal["customer", "owner"] = "customer"


class UserCreate(UserRegister):
    role: UserRole = UserRole.customer


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    phone: Optional[str] = None
    password: Optional[str] = Field(None, min_length=6, max_length=72)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    email: str
    phone: Optional[str]
    role: UserRole
    created_at: datetime


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class RestaurantCreate(BaseModel):
    name: str
    description: Optional[str] = None
    city: str = "Bishkek"
    address: str
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    phone: str
    image_url: Optional[str] = None
    open_time: time
    close_time: time
    average_check: float = Field(0, ge=0)
    requires_prepayment: bool = False


class RestaurantUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    city: Optional[str] = None
    address: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    phone: Optional[str] = None
    image_url: Optional[str] = None
    open_time: Optional[time] = None
    close_time: Optional[time] = None
    average_check: Optional[float] = Field(None, ge=0)
    requires_prepayment: Optional[bool] = None


class RestaurantOut(RestaurantCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
    owner_id: int
    created_at: datetime


class TableCreate(BaseModel):
    restaurant_id: int
    number: int = Field(ge=1)
    capacity: int = Field(ge=1)
    is_available: bool = True


class TableUpdate(BaseModel):
    number: Optional[int] = Field(None, ge=1)
    capacity: Optional[int] = Field(None, ge=1)
    is_available: Optional[bool] = None


class TableOut(TableCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int


class MenuItemCreate(BaseModel):
    category_id: int
    name: str
    description: Optional[str] = None
    price: float = Field(ge=0)
    image_url: Optional[str] = None
    is_available: bool = True


class MenuItemUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    price: Optional[float] = Field(None, ge=0)
    image_url: Optional[str] = None
    is_available: Optional[bool] = None


class MenuItemOut(MenuItemCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int


class MenuCategoryCreate(BaseModel):
    restaurant_id: int
    name: str


class MenuCategoryUpdate(BaseModel):
    name: str


class MenuCategoryOut(MenuCategoryCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
    items: List[MenuItemOut] = []


class BookingCreate(BaseModel):
    table_id: int
    start_at: datetime
    guests_count: int = Field(ge=1)
    comment: Optional[str] = None


class BookingUpdate(BaseModel):
    status: Optional[BookingStatus] = None
    total_amount: Optional[float] = Field(None, ge=0)
    comment: Optional[str] = None


class BookingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    customer_id: int
    restaurant_id: int
    table_id: int
    start_at: datetime
    end_at: datetime
    guests_count: int
    comment: Optional[str]
    status: BookingStatus
    prepayment_amount: float
    total_amount: Optional[float]
    commission_amount: Optional[float]
    created_at: datetime


class ReviewCreate(BaseModel):
    restaurant_id: int
    rating: int = Field(ge=1, le=5)
    comment: Optional[str] = None


class ReviewUpdate(BaseModel):
    rating: Optional[int] = Field(None, ge=1, le=5)
    comment: Optional[str] = None


class ReviewOut(ReviewCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
    customer_id: int
    created_at: datetime