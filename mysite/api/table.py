from datetime import datetime, timedelta
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from mysite.api.auth import check_access, require_roles
from mysite.api.restaurant import get_restaurant_or_404
from mysite.config import BOOKING_HOURS
from mysite.database.db import get_db
from mysite.database.model import Booking, BookingStatus, RestaurantTable, UserProfile, UserRole
from mysite.database.schema import TableCreate, TableOut, TableUpdate

table_router = APIRouter(prefix="/tables", tags=["Tables"])


def get_table_or_404(table_id: int, db: Session) -> RestaurantTable:
    table = db.get(RestaurantTable, table_id)
    if table is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Table not found")
    return table


def is_table_free(db: Session, table_id: int, start_at: datetime, end_at: datetime) -> bool:
    conflict = (
        db.query(Booking)
        .filter(
            Booking.table_id == table_id,
            Booking.status.in_([BookingStatus.pending, BookingStatus.confirmed]),
            Booking.start_at < end_at,
            Booking.end_at > start_at,
        )
        .first()
    )
    return conflict is None


@table_router.get("/", response_model=List[TableOut])
def list_tables(
    restaurant_id: Optional[int] = None,
    start_at: Optional[datetime] = None,
    guests_count: Optional[int] = None,
    db: Session = Depends(get_db),
):
    query = db.query(RestaurantTable)
    if restaurant_id:
        query = query.filter(RestaurantTable.restaurant_id == restaurant_id)
    if guests_count:
        query = query.filter(RestaurantTable.capacity >= guests_count)

    tables = query.order_by(RestaurantTable.number).all()

    if start_at:
        start_at = start_at.replace(tzinfo=None)
        end_at = start_at + timedelta(hours=BOOKING_HOURS)
        tables = [table for table in tables if table.is_available and is_table_free(db, table.id, start_at, end_at)]

    return tables


@table_router.post("/", response_model=TableOut, status_code=status.HTTP_201_CREATED)
def create_table(
    table_data: TableCreate,
    db: Session = Depends(get_db),
    current_user: UserProfile = Depends(require_roles(UserRole.owner, UserRole.admin)),
):
    restaurant = get_restaurant_or_404(table_data.restaurant_id, db)
    check_access(restaurant.owner_id, current_user)

    table = RestaurantTable(**table_data.model_dump())
    db.add(table)
    db.commit()
    db.refresh(table)
    return table


@table_router.get("/{table_id}/", response_model=TableOut)
def detail_table(table_id: int, db: Session = Depends(get_db)):
    return get_table_or_404(table_id, db)


@table_router.put("/{table_id}/", response_model=TableOut)
def update_table(
    table_id: int,
    table_data: TableUpdate,
    db: Session = Depends(get_db),
    current_user: UserProfile = Depends(require_roles(UserRole.owner, UserRole.admin)),
):
    table = get_table_or_404(table_id, db)
    check_access(table.restaurant.owner_id, current_user)

    for field, value in table_data.model_dump(exclude_unset=True).items():
        setattr(table, field, value)

    db.commit()
    db.refresh(table)
    return table


@table_router.delete("/{table_id}/")
def delete_table(
    table_id: int,
    db: Session = Depends(get_db),
    current_user: UserProfile = Depends(require_roles(UserRole.owner, UserRole.admin)),
):
    table = get_table_or_404(table_id, db)
    check_access(table.restaurant.owner_id, current_user)

    if table.bookings:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Table has bookings, make it unavailable")

    db.delete(table)
    db.commit()
    return {"message": "Table deleted"}
