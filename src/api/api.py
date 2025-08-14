from ninja import File
from ninja_extra import NinjaExtraAPI
from ninja_jwt.controller import NinjaJWTDefaultController
from ninja.files import UploadedFile
import cv2
import numpy as np
import base64

from helpers import api_auth_user_required
from helpers.api_predict import detect_and_visualize
from tracker.auth import router as auth_router
from tracker.api import router as track_router

from .schemas import UserSchema, DetectionResponseSchema


api = NinjaExtraAPI()
api.register_controllers(NinjaJWTDefaultController)
api.add_router("/auth", auth_router)
api.add_router("/tracker", track_router)


@api.get("/me", response=UserSchema, auth=api_auth_user_required)
def hello(request):
    print(request.user)
    return request.user


@api.post("/detect", response=DetectionResponseSchema)
def detect_food_items(request, image: UploadedFile = File(...)):
    # Read the uploaded image
    contents = image.read()
    nparr = np.frombuffer(contents, np.uint8)
    img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

    try:
        # Detect food items in the image
        result_bytes, detected_items = detect_and_visualize(img, "helpers/best1.pt")

        if not detected_items:
            return {
                "food_items": [],
                "error": "No food items detected",
                "processed_image": None,
            }

        # Group items by their labels
        grouped_items = {}
        for item in detected_items:
            label = item["label"]
            if label not in grouped_items:
                grouped_items[label] = {
                    "name": label,
                    "count": 1,
                    "confidence": item["confidence"],
                    "nutrition": {
                        "calories": float(item["calories"]),
                        "protein": float(item["proteins"]),
                        "carbs": float(item["carbs"]),
                        "fat": float(item["fats"]),
                    },
                }
            else:
                grouped_items[label]["count"] += 1
                # Update confidence if the new item has higher confidence
                if item["confidence"] > grouped_items[label]["confidence"]:
                    grouped_items[label]["confidence"] = item["confidence"]

        try:
            # Convert the result image to base64 using base64.b64encode
            base64_image = (
                f"data:image/jpg;base64,{base64.b64encode(result_bytes).decode()}"
            )
        except Exception as img_error:
            print(f"Error encoding image: {str(img_error)}")
            base64_image = None

        return {
            "food_items": list(grouped_items.values()),
            "processed_image": base64_image,
        }

    except Exception as e:
        print(f"Error processing image: {str(e)}")
        return {
            "food_items": [],
            "error": "Error processing image",
            "processed_image": None,
        }
