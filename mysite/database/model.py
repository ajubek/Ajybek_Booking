import enum
from datetime import datetime, time
from typing import List, Optional

from sqlalchemy import Boolean, DateTime, Enum, Float, ForeignKey, Integer, String, Text, Time, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from mysite.database.db import Base


class UserRole(str, enum.Enum):
    customer = "customer"
    owner = "owner"
    admin = "admin"


class BookingStatus(str, enum.Enum):
    pending = "pending"
    confirmed = "confirmed"
    rejected = "rejected"
    cancelled = "cancelled"
    completed = "completed"


class UserProfile(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    full_name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    phone: Mapped[Optional[str]] = mapped_column(String(20))
    hashed_password: Mapped[str] = mapped_column(String(255))
    role: Mapped[UserRole] = mapped_column(Enum(UserRole), default=UserRole.customer)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    restaurants: Mapped[List["Restaurant"]] = relationship(back_populates="owner")
    bookings: Mapped[List["Booking"]] = relationship(back_populates="customer")
    reviews: Mapped[List["Review"]] = relationship(back_populates="customer", cascade="all, delete-orphan")

    def __str__(self):
        return self.email


class Restaurant(Base):
    __tablename__ = "restaurants"

    id: Mapped[int] = mapped_column(primary_key=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    name: Mapped[str] = mapped_column(String(150))
    description: Mapped[Optional[str]] = mapped_column(Text)
    city: Mapped[str] = mapped_column(String(50), default="Bishkek")
    address: Mapped[str] = mapped_column(String(255))
    latitude: Mapped[Optional[float]] = mapped_column(Float)
    longitude: Mapped[Optional[float]] = mapped_column(Float)
    phone: Mapped[str] = mapped_column(String(20))
    image_url: Mapped[Optional[str]] = mapped_column(String(500))
    open_time: Mapped[time] = mapped_column(Time)
    close_time: Mapped[time] = mapped_column(Time)
    average_check: Mapped[float] = mapped_column(Float, default=0)
    requires_prepayment: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    owner: Mapped["UserProfile"] = relationship(back_populates="restaurants")
    tables: Mapped[List["RestaurantTable"]] = relationship(back_populates="restaurant", cascade="all, delete-orphan")
    categories: Mapped[List["MenuCategory"]] = relationship(back_populates="restaurant", cascade="all, delete-orphan")
    bookings: Mapped[List["Booking"]] = relationship(back_populates="restaurant")
    reviews: Mapped[List["Review"]] = relationship(back_populates="restaurant", cascade="all, delete-orphan")

    def __str__(self):
        return self.name


class RestaurantTable(Base):
    __tablename__ = "restaurant_tables"

    id: Mapped[int] = mapped_column(primary_key=True)
    restaurant_id: Mapped[int] = mapped_column(ForeignKey("restaurants.id"))
    number: Mapped[int] = mapped_column(Integer)
    capacity: Mapped[int] = mapped_column(Integer)
    is_available: Mapped[bool] = mapped_column(Boolean, default=True)

    restaurant: Mapped["Restaurant"] = relationship(back_populates="tables")
    bookings: Mapped[List["Booking"]] = relationship(back_populates="table")

    def __str__(self):
        return f"Table #{self.number}"


class MenuCategory(Base):
    __tablename__ = "menu_categories"

    id: Mapped[int] = mapped_column(primary_key=True)
    restaurant_id: Mapped[int] = mapped_column(ForeignKey("restaurants.id"))
    name: Mapped[str] = mapped_column(String(100))

    restaurant: Mapped["Restaurant"] = relationship(back_populates="categories")
    items: Mapped[List["MenuItem"]] = relationship(back_populates="category", cascade="all, delete-orphan")

    def __str__(self):
        return self.name


class MenuItem(Base):
    __tablename__ = "menu_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    category_id: Mapped[int] = mapped_column(ForeignKey("menu_categories.id"))
    name: Mapped[str] = mapped_column(String(150))
    description: Mapped[Optional[str]] = mapped_column(Text)
    price: Mapped[float] = mapped_column(Float)
    image_url: Mapped[Optional[str]] = mapped_column(String(500))
    is_available: Mapped[bool] = mapped_column(Boolean, default=True)

    category: Mapped["MenuCategory"] = relationship(back_populates="items")

    def __str__(self):
        return self.name


class Booking(Base):
    __tablename__ = "bookings"

    id: Mapped[int] = mapped_column(primary_key=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    restaurant_id: Mapped[int] = mapped_column(ForeignKey("restaurants.id"))
    table_id: Mapped[int] = mapped_column(ForeignKey("restaurant_tables.id"))
    start_at: Mapped[datetime] = mapped_column(DateTime)
    end_at: Mapped[datetime] = mapped_column(DateTime)
    guests_count: Mapped[int] = mapped_column(Integer)
    comment: Mapped[Optional[str]] = mapped_column(Text)
    status: Mapped[BookingStatus] = mapped_column(Enum(BookingStatus), default=BookingStatus.pending)
    prepayment_amount: Mapped[float] = mapped_column(Float, default=0)
    total_amount: Mapped[Optional[float]] = mapped_column(Float)
    commission_amount: Mapped[Optional[float]] = mapped_column(Float)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    customer: Mapped["UserProfile"] = relationship(back_populates="bookings")
    restaurant: Mapped["Restaurant"] = relationship(back_populates="bookings")
    table: Mapped["RestaurantTable"] = relationship(back_populates="bookings")

    @property
    def restaurant_name(self) -> str:
        return self.restaurant.name

    @property
    def table_number(self) -> int:
        return self.table.number

    @property
    def customer_name(self) -> str:
        return self.customer.full_name

    @property
    def customer_phone(self) -> Optional[str]:
        return self.customer.phone

    def __str__(self):
        return f"Booking #{self.id}"


class Review(Base):
    __tablename__ = "reviews"

    id: Mapped[int] = mapped_column(primary_key=True)
    restaurant_id: Mapped[int] = mapped_column(ForeignKey("restaurants.id"))
    customer_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    rating: Mapped[int] = mapped_column(Integer)
    comment: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    restaurant: Mapped["Restaurant"] = relationship(back_populates="reviews")
    customer: Mapped["UserProfile"] = relationship(back_populates="reviews")

    @property
    def customer_name(self) -> str:
        return self.customer.full_name
