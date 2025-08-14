from ninja import Schema
from typing import List, Optional


# Schemas for API Input/Output
class UserProfileSchema(Schema):
    age: int
    height: float
    weight: float
    goal: str
    daily_calorie_goal: int
    protein_goal: int
    carbs_goal: int
    fat_goal: int


class SignupSchema(Schema):
    username: str
    password: str
    age: int
    height: float
    weight: float
    goal: str  # "gain", "lose", "maintain"


class TokenSchema(Schema):
    access: str
    refresh: str
    username: str


class FoodItemSchema(Schema):
    id: int
    name: str
    calories: int
    carbs: float
    fats: float
    proteins: float
    sugar: float
    fibre: float


class FoodItemListResponseSchema(Schema):
    food_items: List[FoodItemSchema]


class DailyLogSchema(Schema):
    date: str
    total_calories: int
    food_items: List[FoodItemSchema]


class AddFoodSchema(Schema):
    food_id: int
    quantity: int


class TrackResponse(Schema):
    username: str
    age: int
    height: float
    weight: float
    goal: str
    daily_calorie_goal: int


class MealSchema(Schema):
    id: int
    meal_type: str
    meal_time: str
    total_calories: int
    total_protein: float
    total_carbs: float
    total_fats: float
    food_items: List[FoodItemSchema]


class MealCreateSchema(Schema):
    meal_type: str
    meal_time: str
    food_items: List[int]  # List of food item IDs


class MealUpdateSchema(Schema):
    meal_type: str = None
    meal_time: str = None
    food_items: List[int] = None  # List of food item IDs


class MealResponseSchema(Schema):
    id: int
    meal_type: str
    meal_time: str
    total_calories: int
    total_protein: float
    total_carbs: float
    total_fats: float
    food_items: List[FoodItemSchema]


class MealListResponseSchema(Schema):
    meals: List[MealResponseSchema]


class DailyDataSchema(Schema):
    date: str
    calories: float


class DateRangeSummarySchema(Schema):
    avg_calories: float
    calorie_goal: int
    days_on_target: int
    total_days: int
    best_day: Optional[str] = None
    insights: List[str]


class AnalyticsResponseSchema(Schema):
    calories_avg: float
    protein_avg: float
    carbs_avg: float
    fat_avg: float
    calorie_goal: int
    protein_goal: int
    carbs_goal: int
    fat_goal: int
    daily_data: List[DailyDataSchema]
    date_range_summary: DateRangeSummarySchema
