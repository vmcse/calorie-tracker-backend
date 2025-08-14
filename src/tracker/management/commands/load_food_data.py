import os
import django
import pandas as pd
from django.core.management.base import BaseCommand, CommandError
from django.conf import settings
from tracker.models import FoodItem


class Command(BaseCommand):
    help = 'Load food data from Excel file into the database'

    def add_arguments(self, parser):
        parser.add_argument(
            '--file',
            type=str,
            default='food_db.xlsx',
            help='Path to the Excel file (relative to project root)',
        )
        parser.add_argument(
            '--clear',
            action='store_true',
            help='Clear existing food items before loading new data',
        )

    def handle(self, *args, **options):
        
        # Get the base directory (project root)
        base_dir = settings.BASE_DIR
        excel_file_path = os.path.join(base_dir, options['file'])
        
        self.stdout.write(f"Looking for Excel file at: {excel_file_path}")
        
        # Check if file exists
        if not os.path.exists(excel_file_path):
            raise CommandError(f'Excel file not found: {excel_file_path}')
        
        # Clear existing data if requested
        if options['clear']:
            self.stdout.write('Clearing existing food items...')
            FoodItem.objects.all().delete()
            self.stdout.write(self.style.SUCCESS('Existing food items cleared.'))
        
        try:
            # Set up Django environment
            os.environ.setdefault("DJANGO_SETTINGS_MODULE", "api.settings_prod")
            django.setup()

            # Path to the uploaded Excel file
            excel_file_path = "./food_db.xlsx"

            # Read the Excel file
            df = pd.read_excel(excel_file_path)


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

            
        except Exception as e:
            raise CommandError(f'Error loading food data: {str(e)}')