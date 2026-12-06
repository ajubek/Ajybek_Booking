from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from mysite.api.auth import check_access, get_current_user, require_roles
from mysite.database.db import get_db
from mysite.database.model import Booking, BookingStatus, Review, UserProfile, UserRole
from mysite.database.schema import ReviewCreate, ReviewOut, ReviewUpdate

review_router = APIRouter(prefix="/reviews", tags=["Reviews"])


def get_review_or_404(review_id: int, db: Session) -> Review:
    review = db.get(Review, review_id)
    if review is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Review not found")
    return review


@review_router.get("/", response_model=List[ReviewOut])
def list_reviews(restaurant_id: Optional[int] = None, db: Session = Depends(get_db)):
    query = db.query(Review)
    if restaurant_id:
        query = query.filter(Review.restaurant_id == restaurant_id)
    return query.order_by(Review.id.desc()).all()


@review_router.post("/", response_model=ReviewOut, status_code=status.HTTP_201_CREATED)
def create_review(
    review_data: ReviewCreate,
    db: Session = Depends(get_db),
    current_user: UserProfile = Depends(require_roles(UserRole.customer)),
):
    visited = (
        db.query(Booking)
        .filter(
            Booking.customer_id == current_user.id,
            Booking.restaurant_id == review_data.restaurant_id,
            Booking.status == BookingStatus.completed,
        )
        .first()
    )
    if visited is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="You can review only visited restaurants")

    review = Review(**review_data.model_dump(), customer_id=current_user.id)
    db.add(review)
    db.commit()
    db.refresh(review)
    return review


@review_router.get("/{review_id}/", response_model=ReviewOut)
def detail_review(review_id: int, db: Session = Depends(get_db)):
    return get_review_or_404(review_id, db)


@review_router.put("/{review_id}/", response_model=ReviewOut)
def update_review(
    review_id: int,
    review_data: ReviewUpdate,
    db: Session = Depends(get_db),
    current_user: UserProfile = Depends(get_current_user),
):
    review = get_review_or_404(review_id, db)
    check_access(review.customer_id, current_user)

    for field, value in review_data.model_dump(exclude_unset=True).items():
        setattr(review, field, value)

    db.commit()
    db.refresh(review)
    return review


@review_router.delete("/{review_id}/")
def delete_review(review_id: int, db: Session = Depends(get_db), current_user: UserProfile = Depends(get_current_user)):
    review = get_review_or_404(review_id, db)
    check_access(review.customer_id, current_user)

    db.delete(review)
    db.commit()
    return {"message": "Review deleted"}