from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone


# Custom User Model (if you want to extend the default User model)
class User(AbstractUser):
    username = models.CharField(max_length=150, unique=True)

    def __str__(self):
        return self.username


# User Profile Model
class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    age = models.PositiveIntegerField()
    height = models.FloatField()  # Height in cm
    weight = models.FloatField()  # Weight in kg
    GOAL_CHOICES = [
        ("gain", "Gain Weight"),
        ("lose", "Lose Weight"),
        ("maintain", "Maintain Weight"),
    ]
    goal = models.CharField(max_length=10, choices=GOAL_CHOICES, default="maintain")
    daily_calorie_goal = models.PositiveIntegerField(
        default=2000
    )  # Default calorie goal
    protein_goal = models.PositiveIntegerField(default=150)  # in grams
    carbs_goal = models.PositiveIntegerField(default=250)  # in grams
    fat_goal = models.PositiveIntegerField(default=70)  # in grams

    def __str__(self):
        return f"{self.user.username}'s Profile"


# Food Item Model
class FoodItem(models.Model):
    name = models.CharField(max_length=255)
    calories = models.PositiveIntegerField()
    carbs = models.FloatField()  # Carbohydrates in grams
    fats = models.FloatField()  # Fats in grams
    proteins = models.FloatField()  # Proteins in grams
    sugar = models.FloatField()
    fibre = models.FloatField()

    def __str__(self):
        return self.name


class Meal(models.Model):
    MEAL_TYPES = [
        ("breakfast", "Breakfast"),
        ("lunch", "Lunch"),
        ("snack", "Snack"),
        ("dinner", "Dinner"),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="meals")
    meal_type = models.CharField(max_length=10, choices=MEAL_TYPES)
    food_items = models.ManyToManyField(FoodItem, related_name="meals")
    meal_time = models.DateTimeField(default=timezone.now)  # When the meal was consumed

    # Aggregate fields for easier calorie tracking
    total_calories = models.PositiveIntegerField(default=0)
    total_protein = models.FloatField(default=0)
    total_carbs = models.FloatField(default=0)
    total_fats = models.FloatField(default=0)

    def calculate_totals(self):
        """
        Automatically updates total calories, protein, carbs, and fats
        based on the selected food items.
        """
        self.total_calories = sum(item.calories for item in self.food_items.all())
        self.total_protein = sum(item.proteins for item in self.food_items.all())
        self.total_carbs = sum(item.carbs for item in self.food_items.all())
        self.total_fats = sum(item.fats for item in self.food_items.all())
        self.save()

    def __str__(self):
        return f"{self.user.username} - {self.meal_type} on {self.meal_time.strftime('%Y-%m-%d')}"
