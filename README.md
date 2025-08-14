# django-nextjs-backend

delete tracker/mirgations
delete sql.db

python ./manage.py makemigrations tracker
python ./manage.py migrate

python ./load_food_db.py

python ./manage.py createsuperuser

python ./manage.py runserver

conda activate dj
