from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from mysite.api.auth import check_access, require_roles
from mysite.database.db import get_db
from mysite.database.model import Restaurant, UserProfile, UserRole
from mysite.database.schema import RestaurantCreate, RestaurantOut, RestaurantUpdate

restaurant_router = APIRouter(prefix="/restaurants", tags=["Restaurants"])


def get_restaurant_or_404(restaurant_id: int, db: Session) -> Restaurant:
    restaurant = db.get(Restaurant, restaurant_id)
    if restaurant is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Restaurant not found")
    return restaurant


@restaurant_router.get("/", response_model=List[RestaurantOut])
def list_restaurants(city: Optional[str] = None, search: Optional[str] = None, db: Session = Depends(get_db)):
    query = db.query(Restaurant)
    if city:
        query = query.filter(Restaurant.city.ilike(city))
    if search:
        query = query.filter(Restaurant.name.ilike(f"%{search}%"))
    return query.all()


@restaurant_router.post("/", response_model=RestaurantOut, status_code=status.HTTP_201_CREATED)
def create_restaurant(
    restaurant_data: RestaurantCreate,
    db: Session = Depends(get_db),
    current_user: UserProfile = Depends(require_roles(UserRole.owner, UserRole.admin)),
):
    restaurant = Restaurant(**restaurant_data.model_dump(), owner_id=current_user.id)
    db.add(restaurant)
    db.commit()
    db.refresh(restaurant)
    return restaurant


@restaurant_router.get("/{restaurant_id}/", response_model=RestaurantOut)
def detail_restaurant(restaurant_id: int, db: Session = Depends(get_db)):
    return get_restaurant_or_404(restaurant_id, db)


@restaurant_router.put("/{restaurant_id}/", response_model=RestaurantOut)
def update_restaurant(
    restaurant_id: int,
    restaurant_data: RestaurantUpdate,
    db: Session = Depends(get_db),
    current_user: UserProfile = Depends(require_roles(UserRole.owner, UserRole.admin)),
):
    restaurant = get_restaurant_or_404(restaurant_id, db)
    check_access(restaurant.owner_id, current_user)

    for field, value in restaurant_data.model_dump(exclude_unset=True).items():
        setattr(restaurant, field, value)

    db.commit()
    db.refresh(restaurant)
    return restaurant


@restaurant_router.delete("/{restaurant_id}/")
def delete_restaurant(
    restaurant_id: int,
    db: Session = Depends(get_db),
    current_user: UserProfile = Depends(require_roles(UserRole.owner, UserRole.admin)),
):
    restaurant = get_restaurant_or_404(restaurant_id, db)
    check_access(restaurant.owner_id, current_user)

    db.delete(restaurant)
    db.commit()
    return {"message": "Restaurant deleted"}