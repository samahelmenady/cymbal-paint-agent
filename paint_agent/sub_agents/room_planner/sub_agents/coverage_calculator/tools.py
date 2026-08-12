def paint_coverage_calculator(
    ceiling_height_in_m: float,
    room_length_in_m: float,
    room_width_in_m: float,
    num_windows: int,
    num_doors: int,
):
    perimeter = 2 * (room_length_in_m + room_width_in_m)
    wall_area = perimeter * ceiling_height_in_m
    window_area = num_windows * 1.5
    door_area = num_doors * 2

    sq_meters = wall_area - window_area - door_area

    return {"square_meters": sq_meters}