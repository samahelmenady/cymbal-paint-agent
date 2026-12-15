"""Pure validated calculations with decimal container rounding."""
from decimal import Decimal, ROUND_CEILING, ROUND_HALF_UP


def number(value, name, minimum=0, positive=False):
    if isinstance(value, bool):
        raise ValueError(f"{name} must be numeric")
    try:
        result = Decimal(str(value))
    except Exception as exc:
        raise ValueError(f"{name} must be numeric") from exc
    if not result.is_finite() or result < minimum or (positive and result == 0):
        raise ValueError(f"{name} is outside its allowed range")
    return result


def count(value, name, positive=False):
    result = number(value, name, positive=positive)
    if result != result.to_integral_value():
        raise ValueError(f"{name} must be an integer")
    return int(result)


def paint_coverage_calculator(
    ceiling_height_in_m: float,
    room_length_in_m: float,
    room_width_in_m: float,
    num_windows: int,
    num_doors: int,
    window_area_m2: float = 1.5,
    door_area_m2: float = 2.0,
):
    h = number(ceiling_height_in_m, "height", positive=True)
    length = number(room_length_in_m, "length", positive=True)
    width = number(room_width_in_m, "width", positive=True)
    openings = count(num_windows, "windows") * number(window_area_m2, "window area")
    openings += count(num_doors, "doors") * number(door_area_m2, "door area")
    area = 2 * (length + width) * h - openings
    if area < 0:
        raise ValueError("Openings exceed wall area")
    return {"square_meters": float(area)}


def estimate_paint_cost(
    wall_area_m2: float,
    coats: int,
    coverage_rate_m2_per_litre: float,
    price_per_container: float,
    container_litres: float = 2.5,
):
    area = number(wall_area_m2, "area")
    layers = count(coats, "coats", positive=True)
    coverage = number(coverage_rate_m2_per_litre, "coverage", positive=True)
    size = number(container_litres, "container size", positive=True)
    price = number(price_per_container, "price")
    litres = area * layers / coverage
    containers = int((litres / size).to_integral_value(rounding=ROUND_CEILING))
    return {
        "litres": float(litres),
        "container_count": containers,
        "total_cost": float((price * containers).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)),
    }
