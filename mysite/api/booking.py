from datetime import datetime, timedelta
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from mysite.api.auth import get_current_user, require_roles
from mysite.api.table import get_table_or_404, is_table_free
from mysite.config import BOOKING_HOURS, COMMISSION_PERCENT, PREPAYMENT_PERCENT
from mysite.database.db import get_db
from mysite.database.model import Booking, BookingStatus, Restaurant, UserProfile, UserRole
from mysite.database.schema import BookingCreate, BookingOut, BookingUpdate

booking_router = APIRouter(prefix="/bookings", tags=["Bookings"])

STATUS_FLOW = {
    BookingStatus.pending: [BookingStatus.confirmed, BookingStatus.rejected, BookingStatus.cancelled],
    BookingStatus.confirmed: [BookingStatus.completed, BookingStatus.cancelled],
}


def get_booking_or_404(booking_id: int, db: Session) -> Booking:
    booking = db.get(Booking, booking_id)
    if booking is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found")
    return booking


def check_booking_access(booking: Booking, user: UserProfile):
    if user.role == UserRole.admin or user.id in (booking.customer_id, booking.restaurant.owner_id):
        return
    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")


def change_status(booking: Booking, new_status: BookingStatus, user: UserProfile):
    if new_status == booking.status:
        return

    if new_status not in STATUS_FLOW.get(booking.status, []):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Can't change status from {booking.status.value} to {new_status.value}",
        )

    if user.role == UserRole.customer:
        if new_status != BookingStatus.cancelled:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Customer can only cancel booking")
        if booking.start_at <= datetime.now():
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Booking has already started")

    booking.status = new_status


@booking_router.get("/", response_model=List[BookingOut])
def list_bookings(db: Session = Depends(get_db), current_user: UserProfile = Depends(get_current_user)):
    query = db.query(Booking)

    if current_user.role == UserRole.customer:
        query = query.filter(Booking.customer_id == current_user.id)
    elif current_user.role == UserRole.owner:
        query = query.join(Restaurant).filter(Restaurant.owner_id == current_user.id)

    return query.order_by(Booking.start_at.desc()).all()


@booking_router.post("/", response_model=BookingOut, status_code=status.HTTP_201_CREATED)
def create_booking(
    booking_data: BookingCreate,
    db: Session = Depends(get_db),
    current_user: UserProfile = Depends(require_roles(UserRole.customer)),
):
    table = get_table_or_404(booking_data.table_id, db)
    restaurant = table.restaurant

    if not table.is_available:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Table is not available")
    if booking_data.guests_count > table.capacity:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Table is for {table.capacity} guests")

    start_at = booking_data.start_at.replace(tzinfo=None)
    end_at = start_at + timedelta(hours=BOOKING_HOURS)

    if start_at <= datetime.now():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Booking time must be in the future")

    open_at = datetime.combine(start_at.date(), restaurant.open_time)
    close_at = datetime.combine(start_at.date(), restaurant.close_time)
    if close_at <= open_at:
        close_at += timedelta(days=1)
    if start_at < open_at or end_at > close_at:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Restaurant is closed at this time")

    if not is_table_free(db, table.id, start_at, end_at):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Table is already booked for this time")

    prepayment_amount = 0.0
    if restaurant.requires_prepayment:
        prepayment_amount = round(restaurant.average_check * booking_data.guests_count * PREPAYMENT_PERCENT / 100, 2)

    booking = Booking(
        customer_id=current_user.id,
        restaurant_id=restaurant.id,
        table_id=table.id,
        start_at=start_at,
        end_at=end_at,
        guests_count=booking_data.guests_count,
        comment=booking_data.comment,
        prepayment_amount=prepayment_amount,
    )
    db.add(booking)
    db.commit()
    db.refresh(booking)
    return booking


@booking_router.get("/{booking_id}/", response_model=BookingOut)
def detail_booking(booking_id: int, db: Session = Depends(get_db), current_user: UserProfile = Depends(get_current_user)):
    booking = get_booking_or_404(booking_id, db)
    check_booking_access(booking, current_user)
    return booking


@booking_router.put("/{booking_id}/", response_model=BookingOut)
def update_booking(
    booking_id: int,
    booking_data: BookingUpdate,
    db: Session = Depends(get_db),
    current_user: UserProfile = Depends(get_current_user),
):
    booking = get_booking_or_404(booking_id, db)
    check_booking_access(booking, current_user)

    data = booking_data.model_dump(exclude_none=True)

    if "total_amount" in data:
        if current_user.role == UserRole.customer:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Customer can't set total amount")
        booking.total_amount = data["total_amount"]

    if "comment" in data:
        booking.comment = data["comment"]

    if "status" in data:
        change_status(booking, data["status"], current_user)

    if booking.status == BookingStatus.completed:
        if booking.total_amount is None:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Enter total amount to complete booking")
        booking.commission_amount = round(booking.total_amount * COMMISSION_PERCENT / 100, 2)

    db.commit()
    db.refresh(booking)
    return booking


@booking_router.delete("/{booking_id}/")
def delete_booking(booking_id: int, db: Session = Depends(get_db), current_user: UserProfile = Depends(get_current_user)):
    booking = get_booking_or_404(booking_id, db)
    check_booking_access(booking, current_user)

    change_status(booking, BookingStatus.cancelled, current_user)
    db.commit()
    return {"message": "Booking cancelled"}
