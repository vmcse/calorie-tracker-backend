from typing import Optional
from ninja import Schema


class UserSchema(Schema):
    username: str
    is_authenticated: bool
    email: str = None


class NutritionSchema(Schema):
    calories: float
    protein: float
    carbs: float
    fat: float


class FoodItemSchema(Schema):
    name: str
    count: int
    confidence: float
    nutrition: Optional[NutritionSchema] = None


class DetectionResponseSchema(Schema):
    food_items: list[FoodItemSchema]
    error: Optional[str] = None
    processed_image: Optional[str] = None
