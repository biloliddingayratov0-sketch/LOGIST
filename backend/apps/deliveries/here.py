import os

import requests
from rest_framework.exceptions import ValidationError

TABLE = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_"
DIMENSIONS = {"height_cm": "vehicle[height]", "width_cm": "vehicle[width]", "length_cm": "vehicle[length]",
              "gross_weight_kg": "vehicle[grossWeight]", "axle_weight_kg": "vehicle[weightPerAxle]"}


def decode(line):
    """HERE flexible polyline -> [[lat, lng], ...]"""
    numbers, value, shift = [], 0, 0
    for char in line:
        n = TABLE.index(char)
        value |= (n & 31) << shift
        shift += 5
        if not n & 32:
            numbers.append(value)
            value, shift = 0, 0
    factor, third = 10 ** (numbers[1] & 15), (numbers[1] >> 4) & 7
    step = 3 if third else 2
    lat = lng = 0
    points = []
    for i in range(2, len(numbers), step):
        a, b = (~(n >> 1) if n & 1 else n >> 1 for n in numbers[i:i + 2])
        lat, lng = lat + a, lng + b
        points.append([lat / factor, lng / factor])
    return points


def truck_route(vehicle, origin, destination):
    key = os.environ.get("HERE_API_KEY")
    if not key:
        raise ValidationError({"route": "HERE_API_KEY sozlanmagan."})
    if not all(getattr(vehicle, name) for name in DIMENSIONS):
        raise ValidationError({"route": "Transport o‘lchamlari va og‘irligi to‘liq kiritilmagan."})
    params = {"transportMode": "truck", "origin": origin, "destination": destination, "lang": "ru-RU",
              "return": "polyline,summary,actions,instructions", "apiKey": key,
              **{param: getattr(vehicle, name) for name, param in DIMENSIONS.items()}}
    try:
        response = requests.get("https://router.hereapi.com/v8/routes", params=params, timeout=15)
        response.raise_for_status()
        data = response.json()
    except (requests.RequestException, ValueError):
        # Xato matnida kalit bor bo'lishi mumkin, shuning uchun qaytarilmaydi.
        raise ValidationError({"route": "HERE javob bermadi."})
    if not data.get("routes"):
        raise ValidationError({"route": "Bu mashina uchun marshrut topilmadi."})
    sections = data["routes"][0]["sections"]
    notices = [n for s in sections for n in s.get("notices", [])]
    if any(n.get("severity") == "critical" for n in notices):
        raise ValidationError({"route": "Cheklovlarni buzmaydigan marshrut topilmadi."})
    return {
        "points": [p for s in sections for p in decode(s["polyline"])],
        "distance_km": round(sum(s["summary"]["length"] for s in sections) / 1000, 1),
        "duration_min": round(sum(s["summary"]["duration"] for s in sections) / 60),
        "steps": [a["instruction"] for s in sections for a in s.get("actions", [])],
        "warnings": [n.get("title", "") for n in notices],
    }
