from ultralytics import YOLO
import cv2
from tracker.models import FoodItem


def format_food_name(name):
    """Convert hyphenated lowercase name to database format
    Example: 'fish-curry' -> 'Fish curry'
    """
    # First replace hyphens with spaces
    name = name.replace("-", " ")
    # Capitalize only the first letter of the entire string
    return name.capitalize()


# class_mapping = {
#     0: {"label": "aloo-gobi"},
#     1: {"label": "aloo-fry"},
#     2: {"label": "dum-aloo"},
#     3: {"label": "fish-curry"},
#     4: {"label": "ghevar"},
#     5: {"label": "green-chutney"},
#     6: {"label": "gulab-jamun"},
#     7: {"label": "idli"},
#     8: {"label": "jalebi"},
#     9: {"label": "chicken-seekh-kebab"},
#     10: {"label": "kheer"},
#     11: {"label": "kulfi"},
#     12: {"label": "bhature"},
#     13: {"label": "lassi"},
#     14: {"label": "mutton-curry"},
#     15: {"label": "onion-pakoda"},
#     16: {"label": "palak-paneer"},
#     17: {"label": "poha"},
#     18: {"label": "rajma-curry"},
#     19: {"label": "rasmalai"},
#     20: {"label": "samosa"},
#     21: {"label": "shahi-paneer"},
#     22: {"label": "white-rice"},
#     23: {"label": "bhindi-masala"},
#     24: {"label": "chicken-biryani"},
#     25: {"label": "chai"},
#     26: {"label": "chole"},
#     27: {"label": "coconut-chutney"},
#     28: {"label": "dal-tadka"},
#     29: {"label": "dosa"},
# }

class_mapping = {
    0: {"label": "Aloo gobi"},
    1: {"label": "Aloo masala"},
    2: {"label": "Bhatura"},
    3: {"label": "Bhindi masala"},
    4: {"label": "Biryani"},
    5: {"label": "Chai"},
    6: {"label": "Chole"},
    7: {"label": "Coconut chutney"},
    8: {"label": "Dal"},
    9: {"label": "Dosa"},
    10: {"label": "Dum aloo"},
    11: {"label": "Fish curry"},
    12: {"label": "Ghevar"},
    13: {"label": "Green chutney"},
    14: {"label": "Gulab jamun"},
    15: {"label": "Idli"},
    16: {"label": "Jalebi"},
    17: {"label": "Kebab"},
    18: {"label": "Kheer"},
    19: {"label": "Kulfi"},
    20: {"label": "Lassi"},
    21: {"label": "Mutton curry"},
    22: {"label": "Onion pakoda"},
    23: {"label": "Palak paneer"},
    24: {"label": "Poha"},
    25: {"label": "Rajma curry"},
    26: {"label": "RasMalai"},
    27: {"label": "Samosa"},
    28: {"label": "Shahi paneer"},
    29: {"label": "WhiteRice"},
}


def calculate_total_calories(class_label, count):
    class_info = class_mapping.get(class_label, {"label": "unknown", "calories": 0})
    calories_per_item = class_info["calories"]
    total_calories = count * calories_per_item
    return total_calories


def detect_and_visualize(img, model_path="./best.pt", confidence_threshold=0.25):
    model = YOLO(model_path)
    print(FoodItem.objects.filter(name="Lassi").exists())
    print(FoodItem.objects.filter(name__iexact="lassi").exists())
    results = model.predict(source=img, conf=confidence_threshold)
    float_detections = results[0].boxes.xyxy.tolist()
    detections = [[int(value) for value in detection] for detection in float_detections]
    confidences = results[0].boxes.conf.tolist()
    float_classes = results[0].boxes.cls.tolist()
    classes = [int(value) for value in float_classes]

    resized_img = cv2.resize(img, (800, 400))
    scaling_factor_x = 800 / img.shape[1]
    scaling_factor_y = 400 / img.shape[0]

    detected_items = []

    for i in range(len(detections)):
        box = detections[i]
        resized_box = [
            int(box[0] * scaling_factor_x),
            int(box[1] * scaling_factor_y),
            int(box[2] * scaling_factor_x),
            int(box[3] * scaling_factor_y),
        ]
        class_index = classes[i]
        conf = confidences[i]

        print(class_index)

        if conf > 0.4 and class_index in class_mapping:
            # Get the food name from class mapping and format it
            model_food_name = class_mapping[class_index]["label"]
            db_food_name = model_food_name  # format_food_name(model_food_name)
            if class_index == 4:
                db_food_name = "Chicken biryani"
            if class_index == 17:
                db_food_name = "Chicken seekh kebab"
            print(db_food_name)

            # Try to get the food item from database
            try:
                food_item = FoodItem.objects.get(name=db_food_name)
                detected_items.append(
                    {
                        "label": db_food_name,  # Keep original name for frontend
                        "calories": food_item.calories,
                        "carbs": food_item.carbs,
                        "fats": food_item.fats,
                        "proteins": food_item.proteins,
                        "sugar": food_item.sugar,
                        "fibre": food_item.fibre,
                        "confidence": conf,
                        "count": 1,
                    }
                )

                # Draw on image
                cv2.putText(
                    resized_img,
                    f"{model_food_name} ({food_item.calories} kcal) {conf:.3f}",
                    (resized_box[0], resized_box[1]),
                    cv2.FONT_HERSHEY_PLAIN,
                    1,
                    (255, 0, 0),
                    2,
                )
                cv2.rectangle(
                    resized_img,
                    (resized_box[0], resized_box[1]),
                    (resized_box[2], resized_box[3]),
                    (255, 0, 255),
                    2,
                )
            except FoodItem.DoesNotExist:
                print(f"Food item not found in database: {db_food_name}")
                continue

    # Convert the OpenCV image to bytes
    _, result_image = cv2.imencode(".jpg", resized_img)
    result_bytes = result_image.tobytes()

    return result_bytes, detected_items
