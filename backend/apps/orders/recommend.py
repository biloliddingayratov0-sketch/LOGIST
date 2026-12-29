from math import asin, cos, radians, sin, sqrt

from apps.deliveries.models import Delivery
from apps.tracking.models import GPSLocation
from apps.vehicles.models import Vehicle

ACTIVE = ["ASSIGNED", "PICKED_UP", "IN_TRANSIT"]


def km(lat1, lng1, lat2, lng2):
    lat1, lng1, lat2, lng2 = (radians(float(x)) for x in (lat1, lng1, lat2, lng2))
    a = sin((lat2 - lat1) / 2) ** 2 + cos(lat1) * cos(lat2) * sin((lng2 - lng1) / 2) ** 2
    return 12742 * asin(sqrt(a))


def recommend(order):
    """Bo'sh haydovchilar: mashinasi soz va yuk sig'adi. Eng yaqini birinchi."""
    active = Delivery.objects.filter(company_id=order.company_id, status__in=ACTIVE)
    vehicles = (Vehicle.objects.filter(company_id=order.company_id, is_archived=False, condition="OK",
                                       capacity_kg__gte=order.weight_kg, driver__is_active=True,
                                       driver__is_archived=False, driver__user__is_active=True)
                .exclude(pk__in=active.values("vehicle")).exclude(driver__in=active.values("driver"))
                .select_related("driver__user"))
    rows = []
    for vehicle in vehicles:
        point = GPSLocation.objects.filter(delivery__driver=vehicle.driver).order_by("-recorded_at").first()
        known = point is not None and order.pickup_lat is not None and order.pickup_lng is not None
        rows.append({
            "driver": vehicle.driver_id, "vehicle": vehicle.pk,
            "name": vehicle.driver.user.full_name or vehicle.driver.user.email,
            "plate": vehicle.plate_number, "capacity_kg": vehicle.capacity_kg,
            "distance_km": round(km(point.latitude, point.longitude, order.pickup_lat, order.pickup_lng), 1) if known else None,
            "location_at": point.recorded_at if known else None,
        })
    return sorted(rows, key=lambda r: (r["distance_km"] is None, r["distance_km"] or 0, r["capacity_kg"]))
