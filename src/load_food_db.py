import os
import django
import pandas as pd

# Set up Django environment
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "api.settings")
django.setup()

from tracker.models import FoodItem

# Path to the uploaded Excel file
excel_file_path = "./food_db.xlsx"

# Read the Excel file
df = pd.read_excel(excel_file_path)

# Mapping columns (ensure they match the Excel sheet)
# column_mapping = {
#     "name": "name",
#     "calories": "calories",
#     "carbs": "carbs",
#     "fats": "fats",
#     "proteins": "proteins",
#     "sugar": "sugar",
#     "fibre": "fibre",
# }
#
# # Rename columns in DataFrame
# df = df.rename(columns=column_mapping)

# Fill NaN values with 0 to avoid issues with FloatFields
df = df.fillna(0)

# Insert data into the database
food_items = [
    FoodItem(
        name=row["food_name"],
        calories=row["energy_kcal"],
        carbs=row["carb_g"],
        fats=row["fat_g"],
        proteins=row["protein_g"],
        sugar=row["freesugar_g"],
        fibre=row["fibre_g"],
    )
    for _, row in df.iterrows()
]

# Bulk create entries for efficiency
FoodItem.objects.bulk_create(food_items)

print("Data successfully loaded into the FoodItem model!")
