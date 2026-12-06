from sqladmin import ModelView

from mysite.database.model import Booking, MenuCategory, MenuItem, Restaurant, RestaurantTable, Review, UserProfile


class UserAdmin(ModelView, model=UserProfile):
    can_create = False
    column_list = [UserProfile.id, UserProfile.full_name, UserProfile.email, UserProfile.role, UserProfile.created_at]
    column_details_exclude_list = [UserProfile.hashed_password]
    form_columns = [UserProfile.full_name, UserProfile.phone, UserProfile.role]


class RestaurantAdmin(ModelView, model=Restaurant):
    column_list = [Restaurant.id, Restaurant.name, Restaurant.owner, Restaurant.city, Restaurant.phone]
    form_excluded_columns = [Restaurant.bookings, Restaurant.reviews, Restaurant.created_at]


class TableAdmin(ModelView, model=RestaurantTable):
    column_list = [
        RestaurantTable.id,
        RestaurantTable.restaurant,
        RestaurantTable.number,
        RestaurantTable.capacity,
        RestaurantTable.is_available,
    ]
    form_excluded_columns = [RestaurantTable.bookings]


class MenuCategoryAdmin(ModelView, model=MenuCategory):
    column_list = [MenuCategory.id, MenuCategory.restaurant, MenuCategory.name]


class MenuItemAdmin(ModelView, model=MenuItem):
    column_list = [MenuItem.id, MenuItem.category, MenuItem.name, MenuItem.price, MenuItem.is_available]


class BookingAdmin(ModelView, model=Booking):
    can_create = False
    column_list = [
        Booking.id,
        Booking.restaurant,
        Booking.customer,
        Booking.start_at,
        Booking.guests_count,
        Booking.status,
        Booking.total_amount,
        Booking.commission_amount,
    ]
    form_columns = [Booking.status, Booking.total_amount, Booking.comment]


class ReviewAdmin(ModelView, model=Review):
    can_create = False
    column_list = [Review.id, Review.restaurant, Review.customer, Review.rating, Review.comment]