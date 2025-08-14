from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import make_password
from ninja import Router
from ninja_jwt.tokens import RefreshToken
from .models import UserProfile
from .schemas import UserProfileSchema, TokenSchema, SignupSchema
from helpers import api_auth_user_required
from django.shortcuts import get_object_or_404

router = Router()
User = get_user_model()


def calculate_daily_calorie_goal(
    weight: float, height: float, age: int, goal: str
) -> int:
    """Calculate the daily calorie goal based on weight, height, age, and goal."""
    bmr = 10 * weight + 6.25 * height - 5 * age + 5  # Male BMR
    if goal == "gain":
        return int(bmr * 1.2 + 500)
    elif goal == "lose":
        return int(bmr * 1.2 - 500)
    return int(bmr * 1.2)


def calculate_macronutrient_goals(calories: int) -> tuple:
    """
    Calculate macronutrient goals based on calorie intake.
    - Protein: 25% of calories / 4 (grams)
    - Carbs: 50% of calories / 4 (grams)
    - Fat: 25% of calories / 9 (grams)
    """
    protein = int((0.25 * calories) / 4)
    carbs = int((0.50 * calories) / 4)
    fat = int((0.25 * calories) / 9)
    return protein, carbs, fat


@router.post("/signup", response={201: TokenSchema, 400: dict})
def signup(request, data: SignupSchema):
    if User.objects.filter(username=data.username).exists():
        return 400, {"error": "Username already exists"}

    # Create user
    user = User.objects.create(
        username=data.username,
        password=make_password(data.password),
    )

    # Calculate daily calorie goal
    daily_calorie_goal = calculate_daily_calorie_goal(
        data.weight, data.height, data.age, data.goal
    )

    # Calculate macronutrient goals
    protein_goal, carbs_goal, fat_goal = calculate_macronutrient_goals(
        daily_calorie_goal
    )

    # Create user profile
    UserProfile.objects.create(
        user=user,
        age=data.age,
        height=data.height,
        weight=data.weight,
        goal=data.goal,
        daily_calorie_goal=daily_calorie_goal,
        protein_goal=protein_goal,
        carbs_goal=carbs_goal,
        fat_goal=fat_goal,
    )

    # Generate tokens
    refresh = RefreshToken.for_user(user)
    access = str(refresh.access_token)

    return 201, {"username": user.username, "access": access, "refresh": str(refresh)}


@router.get(
    "/profile",
    response={200: UserProfileSchema, 404: dict},
    auth=api_auth_user_required,
)
def get_user_profile(request):
    """
    Retrieve the authenticated user's profile.
    """
    user_profile = get_object_or_404(UserProfile, user=request.user)
    return 200, {
        "age": user_profile.age,
        "height": user_profile.height,
        "weight": user_profile.weight,
        "goal": user_profile.goal,
        "daily_calorie_goal": user_profile.daily_calorie_goal,
        "protein_goal": user_profile.protein_goal,
        "carbs_goal": user_profile.carbs_goal,
        "fat_goal": user_profile.fat_goal,
    }
