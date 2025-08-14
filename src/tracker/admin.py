from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User, UserProfile, FoodItem, Meal

# Register the custom User model
admin.site.register(User, UserAdmin)

# Register other models
admin.site.register(UserProfile)
admin.site.register(FoodItem)
admin.site.register(Meal)
