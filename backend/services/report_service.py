"""PDF estimate report builder using ReportLab."""
from io import BytesIO


def build_estimate_pdf(estimate_result: dict, *, product: dict | None = None, mode_label: str = "", catalog_info: dict | None = None) -> BytesIO:
    from reportlab.lib.pagesizes import letter
    from reportlab.pdfgen import canvas

    buffer = BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=letter)
    pdf.setTitle("Cymbal Paint Studio Estimate")
    y = 750
    for line in _report_lines(
        estimate_result,
        product=product,
        mode_label=mode_label,
        catalog_info=catalog_info,
    ):
        if y < 60:
            pdf.showPage()
            y = 750
        pdf.drawString(54, y, line[:105])
        y -= 20
    pdf.save()
    buffer.seek(0)
    return buffer


def _report_lines(estimate_result: dict, *, product=None, mode_label="", catalog_info=None) -> list[str]:
    product = product or {}
    catalog_info = catalog_info or {}
    lines = [
        "Cymbal Paint Studio - Project Estimate",
        f"Mode: {mode_label or 'configured mode'}",
        f"Catalog: {catalog_info.get('source_label', 'unknown')}",
    ]
    if product.get("synthetic") or catalog_info.get("synthetic"):
        lines.append("Notice: Synthetic fixture data used where marked; not live store inventory.")
    lines.extend([
        "",
        f"Selected product: {product.get('name', 'unknown')}",
        f"Product source ID: {estimate_result.get('source_id', 'not available')}",
        f"Coverage rate: {product.get('coverage_rate', 'unknown')} m2/L",
        f"Container size: {product.get('container_litres', 'unknown')} L",
        "",
        f"Rooms ({len(estimate_result['rooms'])}):",
    ])
    room_estimates = estimate_result.get("room_estimates")
    if room_estimates:
        for room in room_estimates:
            color_suffix = f", color: {room['color']}" if room.get("color") else ""
            lines.append(
                f"  - {room['name']}: {room['area']:.2f} m2, {room['coats']} coat(s), "
                f"{room['litres']:.2f} L{color_suffix}"
            )
    else:
        for room in estimate_result["rooms"]:
            lines.append(f"  - {room['name']}: {room['area']:.2f} m2, {room['coats']} coat(s)")
    if estimate_result.get("total_area_m2") is not None:
        lines.append(f"Total wall area (1 coat): {estimate_result['total_area_m2']:.2f} m2")
    if estimate_result.get("total_painted_area_m2") is not None:
        lines.append(f"Total painted area (with coats): {estimate_result['total_painted_area_m2']:.2f} m2")
    lines.extend([
        "",
        f"Total paint required (pooled before rounding): {estimate_result['litres']:.2f} L",
        f"Containers required: {estimate_result['container_count']}",
        f"Estimated total: {estimate_result['total_cost']:.2f} {estimate_result.get('currency', '')}",
        f"Purchase assumption: {estimate_result['purchasing']}",
        "",
        "Note: Standard PDF fonts render Latin/English text only; confirm specifications before purchase.",
    ])
    return lines
