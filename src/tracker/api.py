from ninja import NinjaAPI, Router
from django.shortcuts import get_object_or_404
from django.contrib.auth import get_user_model
from tracker.models import UserProfile, FoodItem, Meal
from .schemas import (
    AddFoodSchema,
    FoodItemSchema,
    TrackResponse,
    MealSchema,
    MealCreateSchema,
    MealUpdateSchema,
    MealResponseSchema,
    MealListResponseSchema,
    FoodItemListResponseSchema,
    AnalyticsResponseSchema,
)
from datetime import date, datetime, timedelta
from django.http import JsonResponse
from helpers import api_auth_user_required
from typing import List
from django.utils import timezone
from django.db.models import Avg, Sum, Count, F, Q
import random

User = get_user_model()
api = NinjaAPI()
router = Router()


@router.get("/track", response=TrackResponse, auth=api_auth_user_required)
def get_user_track(request):
    """Fetch user's calorie tracking data"""
    print(request)
    user_profile = get_object_or_404(UserProfile, user=request.user)

    return {
        "username": request.user.username,
        "age": user_profile.age,
        "height": user_profile.height,
        "weight": user_profile.weight,
        "goal": user_profile.goal,
        "daily_calorie_goal": user_profile.daily_calorie_goal,
    }


# Analytics endpoint
@router.get("/analytics", response=AnalyticsResponseSchema, auth=api_auth_user_required)
def get_analytics(request, start_date: str = None, end_date: str = None):
    """Fetch analytics data for the user"""
    user_profile = get_object_or_404(UserProfile, user=request.user)

    # Parse date range or use default (last 7 days)
    end_date_obj = datetime.now().date()
    if end_date:
        try:
            end_date_obj = datetime.strptime(end_date, "%Y-%m-%d").date()
        except ValueError:
            pass

    # Default to last 7 days if no start date is provided
    start_date_obj = end_date_obj - timedelta(days=7)
    if start_date:
        try:
            start_date_obj = datetime.strptime(start_date, "%Y-%m-%d").date()
        except ValueError:
            pass

    # Get meals in the date range
    meals = Meal.objects.filter(
        user=request.user,
        meal_time__date__gte=start_date_obj,
        meal_time__date__lte=end_date_obj,
    ).prefetch_related("food_items")

    # Calculate averages
    total_days = (end_date_obj - start_date_obj).days + 1

    # Initialize daily data
    daily_data = []
    current_date = start_date_obj

    # Generate daily data
    while current_date <= end_date_obj:
        day_meals = meals.filter(meal_time__date=current_date)
        day_calories = sum(meal.total_calories for meal in day_meals)

        daily_data.append(
            {"date": current_date.strftime("%Y-%m-%d"), "calories": day_calories}
        )

        current_date += timedelta(days=1)

    # Calculate averages
    if meals.exists():
        calories_avg = sum(meal.total_calories for meal in meals) / total_days
        protein_avg = sum(meal.total_protein for meal in meals) / total_days
        carbs_avg = sum(meal.total_carbs for meal in meals) / total_days
        fat_avg = sum(meal.total_fats for meal in meals) / total_days
    else:
        calories_avg = protein_avg = carbs_avg = fat_avg = 0

    # Calculate days on target (within 10% of calorie goal)
    calorie_goal = user_profile.daily_calorie_goal
    margin = calorie_goal * 0.1
    days_on_target = 0
    best_day = None
    best_day_diff = float("inf")

    for day_data in daily_data:
        day_calories = day_data["calories"]
        diff = abs(day_calories - calorie_goal)

        if diff <= margin:
            days_on_target += 1

        if diff < best_day_diff and day_calories > 0:
            best_day_diff = diff
            best_day = day_data["date"]

    # Generate insights
    insights = []

    if calories_avg > calorie_goal * 1.1:
        insights.append(
            f"Your average calorie intake is {round(calories_avg - calorie_goal)} calories above your goal."
        )
    elif calories_avg < calorie_goal * 0.9:
        insights.append(
            f"Your average calorie intake is {round(calorie_goal - calories_avg)} calories below your goal."
        )
    else:
        insights.append("You're doing great at staying close to your calorie goal!")

    protein_goal = user_profile.protein_goal or 150
    if protein_avg < protein_goal * 0.8:
        insights.append(
            f"Consider increasing your protein intake to reach your goal of {protein_goal}g per day."
        )
    elif protein_avg > protein_goal * 1.2:
        insights.append(
            f"Your protein intake is higher than your goal of {protein_goal}g per day."
        )

    carbs_goal = user_profile.carbs_goal or 250
    fat_goal = user_profile.fat_goal or 70

    if days_on_target >= total_days * 0.7:
        insights.append(
            f"Great job! You stayed on target for {days_on_target} out of {total_days} days."
        )
    elif days_on_target <= total_days * 0.3:
        insights.append(
            f"You were on target for only {days_on_target} out of {total_days} days. Try to be more consistent."
        )

    # Return analytics data
    return {
        "calories_avg": calories_avg,
        "protein_avg": protein_avg,
        "carbs_avg": carbs_avg,
        "fat_avg": fat_avg,
        "calorie_goal": calorie_goal,
        "protein_goal": protein_goal,
        "carbs_goal": carbs_goal,
        "fat_goal": fat_goal,
        "daily_data": daily_data,
        "date_range_summary": {
            "avg_calories": calories_avg,
            "calorie_goal": calorie_goal,
            "days_on_target": days_on_target,
            "total_days": total_days,
            "best_day": best_day,
            "insights": insights,
        },
    }


# Food Items endpoint
@router.get(
    "/food-items", response=FoodItemListResponseSchema, auth=api_auth_user_required
)
def list_food_items(request, search: str = None):
    """Get all available food items, with optional search filter"""
    queryset = FoodItem.objects.all()

    if search:
        queryset = queryset.filter(name__icontains=search)

    # Limit to 100 items for performance
    queryset = queryset[:100]

    food_items = [
        {
            "id": item.id,
            "name": item.name,
            "calories": item.calories,
            "carbs": item.carbs,
            "fats": item.fats,
            "proteins": item.proteins,
            "sugar": item.sugar,
            "fibre": item.fibre,
        }
        for item in queryset
    ]

    return {"food_items": food_items}


# Meal CRUD operations
@router.get("/meals", response=MealListResponseSchema, auth=api_auth_user_required)
def list_meals(request):
    """Get all meals for the authenticated user"""
    meals = Meal.objects.filter(user=request.user).prefetch_related("food_items")

    meal_list = []
    for meal in meals:
        food_items = [
            {
                "id": item.id,
                "name": item.name,
                "calories": item.calories,
                "carbs": item.carbs,
                "fats": item.fats,
                "proteins": item.proteins,
                "sugar": item.sugar,
                "fibre": item.fibre,
            }
            for item in meal.food_items.all()
        ]

        meal_list.append(
            {
                "id": meal.id,
                "meal_type": meal.meal_type,
                "meal_time": meal.meal_time.isoformat(),
                "total_calories": meal.total_calories,
                "total_protein": meal.total_protein,
                "total_carbs": meal.total_carbs,
                "total_fats": meal.total_fats,
                "food_items": food_items,
            }
        )

    return {"meals": meal_list}


@router.get(
    "/meals/{meal_id}", response=MealResponseSchema, auth=api_auth_user_required
)
def get_meal(request, meal_id: int):
    """Get a specific meal by ID"""
    meal = get_object_or_404(Meal, id=meal_id, user=request.user)

    food_items = [
        {
            "id": item.id,
            "name": item.name,
            "calories": item.calories,
            "carbs": item.carbs,
            "fats": item.fats,
            "proteins": item.proteins,
            "sugar": item.sugar,
            "fibre": item.fibre,
        }
        for item in meal.food_items.all()
    ]

    return {
        "id": meal.id,
        "meal_type": meal.meal_type,
        "meal_time": meal.meal_time.isoformat(),
        "total_calories": meal.total_calories,
        "total_protein": meal.total_protein,
        "total_carbs": meal.total_carbs,
        "total_fats": meal.total_fats,
        "food_items": food_items,
    }


@router.post("/meals", response=MealResponseSchema, auth=api_auth_user_required)
def create_meal(request, payload: MealCreateSchema):
    """Create a new meal"""
    # Create the meal
    meal = Meal.objects.create(
        user=request.user,
        meal_type=payload.meal_type,
        meal_time=(
            datetime.fromisoformat(payload.meal_time)
            if payload.meal_time
            else timezone.now()
        ),
    )

    # Add food items
    food_items = FoodItem.objects.filter(id__in=payload.food_items)
    meal.food_items.set(food_items)

    # Calculate totals
    meal.calculate_totals()

    # Return the created meal
    food_items_data = [
        {
            "id": item.id,
            "name": item.name,
            "calories": item.calories,
            "carbs": item.carbs,
            "fats": item.fats,
            "proteins": item.proteins,
            "sugar": item.sugar,
            "fibre": item.fibre,
        }
        for item in meal.food_items.all()
    ]

    return {
        "id": meal.id,
        "meal_type": meal.meal_type,
        "meal_time": meal.meal_time.isoformat(),
        "total_calories": meal.total_calories,
        "total_protein": meal.total_protein,
        "total_carbs": meal.total_carbs,
        "total_fats": meal.total_fats,
        "food_items": food_items_data,
    }


@router.put(
    "/meals/{meal_id}", response=MealResponseSchema, auth=api_auth_user_required
)
def update_meal(request, meal_id: int, payload: MealUpdateSchema):
    """Update an existing meal"""
    meal = get_object_or_404(Meal, id=meal_id, user=request.user)

    # Update meal fields if provided
    if payload.meal_type is not None:
        meal.meal_type = payload.meal_type

    if payload.meal_time is not None:
        meal.meal_time = datetime.fromisoformat(payload.meal_time)

    # Update food items if provided
    if payload.food_items is not None:
        food_items = FoodItem.objects.filter(id__in=payload.food_items)
        meal.food_items.set(food_items)

    # Save changes and recalculate totals
    meal.save()
    meal.calculate_totals()

    # Return the updated meal
    food_items_data = [
        {
            "id": item.id,
            "name": item.name,
            "calories": item.calories,
            "carbs": item.carbs,
            "fats": item.fats,
            "proteins": item.proteins,
            "sugar": item.sugar,
            "fibre": item.fibre,
        }
        for item in meal.food_items.all()
    ]

    return {
        "id": meal.id,
        "meal_type": meal.meal_type,
        "meal_time": meal.meal_time.isoformat(),
        "total_calories": meal.total_calories,
        "total_protein": meal.total_protein,
        "total_carbs": meal.total_carbs,
        "total_fats": meal.total_fats,
        "food_items": food_items_data,
    }


@router.delete("/meals/{meal_id}", auth=api_auth_user_required)
def delete_meal(request, meal_id: int):
    """Delete a meal"""
    meal = get_object_or_404(Meal, id=meal_id, user=request.user)
    meal.delete()

    return {"success": True, "message": "Meal deleted successfully"}
