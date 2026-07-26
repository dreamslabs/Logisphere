from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from django import template

register = template.Library()


def _to_decimal(value):
    if value is None or value == "":
        return Decimal("0")
    if isinstance(value, Decimal):
        return value
    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        return Decimal("0")


def _format_intdot(value, decimals=0):
    number = _to_decimal(value)
    if decimals == 0:
        number = number.quantize(Decimal("1"), rounding=ROUND_HALF_UP)
        return f"{int(number):,}".replace(",", ".")

    quantized = number.quantize(Decimal(10) ** -decimals, rounding=ROUND_HALF_UP)
    formatted = f"{quantized:,.{decimals}f}"
    whole, _, fraction = formatted.partition(".")
    return f"{whole.replace(',', '.')},{fraction}"


@register.filter
def intdot(value, decimals=0):
    """Format angka dengan pemisah ribuan titik, mis. 48.050."""
    try:
        decimals = int(decimals)
    except (TypeError, ValueError):
        decimals = 0
    return _format_intdot(value, decimals)


@register.filter
def idr(value):
    """Format nominal Rupiah, mis. Rp 3.603.750."""
    return f"Rp {_format_intdot(value, 0)}"


def _page_range(page_obj, window=2):
    if not page_obj or not page_obj.paginator.num_pages:
        return []

    current = page_obj.number
    total = page_obj.paginator.num_pages

    if total <= 7:
        return list(range(1, total + 1))

    pages = {1, total}
    for i in range(current - window, current + window + 1):
        if 1 <= i <= total:
            pages.add(i)

    result = []
    previous = 0
    for number in sorted(pages):
        if previous and number - previous > 1:
            result.append(None)
        result.append(number)
        previous = number
    return result


@register.inclusion_tag("includes/pagination.html", takes_context=True)
def paginate_bar(context, page_obj, page_param="page"):
    paginator = getattr(page_obj, "paginator", None)
    total = paginator.count if paginator else 0

    return {
        "page_obj": page_obj,
        "page_param": page_param,
        "query_string": context.get("query_string", ""),
        "page_range": _page_range(page_obj),
        "total": total,
        "start_index": page_obj.start_index() if total else 0,
        "end_index": page_obj.end_index() if total else 0,
        "num_pages": paginator.num_pages if paginator else 1,
    }
