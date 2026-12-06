from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from mysite.api.auth import check_access, require_roles
from mysite.api.restaurant import get_restaurant_or_404
from mysite.database.db import get_db
from mysite.database.model import MenuCategory, MenuItem, UserProfile, UserRole
from mysite.database.schema import (
    MenuCategoryCreate,
    MenuCategoryOut,
    MenuCategoryUpdate,
    MenuItemCreate,
    MenuItemOut,
    MenuItemUpdate,
)

category_router = APIRouter(prefix="/menu_categories", tags=["Menu Categories"])
item_router = APIRouter(prefix="/menu_items", tags=["Menu Items"])


def get_category_or_404(category_id: int, db: Session) -> MenuCategory:
    category = db.get(MenuCategory, category_id)
    if category is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found")
    return category


def get_item_or_404(item_id: int, db: Session) -> MenuItem:
    item = db.get(MenuItem, item_id)
    if item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Menu item not found")
    return item


@category_router.get("/", response_model=List[MenuCategoryOut])
def list_categories(restaurant_id: Optional[int] = None, db: Session = Depends(get_db)):
    query = db.query(MenuCategory)
    if restaurant_id:
        query = query.filter(MenuCategory.restaurant_id == restaurant_id)
    return query.all()


@category_router.post("/", response_model=MenuCategoryOut, status_code=status.HTTP_201_CREATED)
def create_category(
    category_data: MenuCategoryCreate,
    db: Session = Depends(get_db),
    current_user: UserProfile = Depends(require_roles(UserRole.owner, UserRole.admin)),
):
    restaurant = get_restaurant_or_404(category_data.restaurant_id, db)
    check_access(restaurant.owner_id, current_user)

    category = MenuCategory(**category_data.model_dump())
    db.add(category)
    db.commit()
    db.refresh(category)
    return category


@category_router.get("/{category_id}/", response_model=MenuCategoryOut)
def detail_category(category_id: int, db: Session = Depends(get_db)):
    return get_category_or_404(category_id, db)


@category_router.put("/{category_id}/", response_model=MenuCategoryOut)
def update_category(
    category_id: int,
    category_data: MenuCategoryUpdate,
    db: Session = Depends(get_db),
    current_user: UserProfile = Depends(require_roles(UserRole.owner, UserRole.admin)),
):
    category = get_category_or_404(category_id, db)
    check_access(category.restaurant.owner_id, current_user)

    category.name = category_data.name
    db.commit()
    db.refresh(category)
    return category


@category_router.delete("/{category_id}/")
def delete_category(
    category_id: int,
    db: Session = Depends(get_db),
    current_user: UserProfile = Depends(require_roles(UserRole.owner, UserRole.admin)),
):
    category = get_category_or_404(category_id, db)
    check_access(category.restaurant.owner_id, current_user)

    db.delete(category)
    db.commit()
    return {"message": "Category deleted"}


@item_router.get("/", response_model=List[MenuItemOut])
def list_items(category_id: Optional[int] = None, db: Session = Depends(get_db)):
    query = db.query(MenuItem)
    if category_id:
        query = query.filter(MenuItem.category_id == category_id)
    return query.all()


@item_router.post("/", response_model=MenuItemOut, status_code=status.HTTP_201_CREATED)
def create_item(
    item_data: MenuItemCreate,
    db: Session = Depends(get_db),
    current_user: UserProfile = Depends(require_roles(UserRole.owner, UserRole.admin)),
):
    category = get_category_or_404(item_data.category_id, db)
    check_access(category.restaurant.owner_id, current_user)

    item = MenuItem(**item_data.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@item_router.get("/{item_id}/", response_model=MenuItemOut)
def detail_item(item_id: int, db: Session = Depends(get_db)):
    return get_item_or_404(item_id, db)


@item_router.put("/{item_id}/", response_model=MenuItemOut)
def update_item(
    item_id: int,
    item_data: MenuItemUpdate,
    db: Session = Depends(get_db),
    current_user: UserProfile = Depends(require_roles(UserRole.owner, UserRole.admin)),
):
    item = get_item_or_404(item_id, db)
    check_access(item.category.restaurant.owner_id, current_user)

    for field, value in item_data.model_dump(exclude_unset=True).items():
        setattr(item, field, value)

    db.commit()
    db.refresh(item)
    return item


@item_router.delete("/{item_id}/")
def delete_item(
    item_id: int,
    db: Session = Depends(get_db),
    current_user: UserProfile = Depends(require_roles(UserRole.owner, UserRole.admin)),
):
    item = get_item_or_404(item_id, db)
    check_access(item.category.restaurant.owner_id, current_user)

    db.delete(item)
    db.commit()
    return {"message": "Menu item deleted"}