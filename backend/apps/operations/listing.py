from django.db.models import Q
from django.core.paginator import Paginator
from urllib.parse import urlencode


def apply_search(qs, search, *fields):
    if not search:
        return qs
    clause = Q()
    for field in fields:
        clause |= Q(**{f"{field}__icontains": search})
    return qs.filter(clause)


def paginate(request, queryset, *, per_page=5, page_param="page"):
    paginator = Paginator(queryset, per_page)
    page_number = request.GET.get(page_param) or 1
    return paginator.get_page(page_number)


def query_string(request, *, exclude=("page", "do_page", "pending_page", "label_page"), extra=None):
    params = []
    for key, value in request.GET.items():
        if key in exclude or value == "":
            continue
        params.append((key, value))
    if extra:
        for key, value in extra.items():
            if value not in (None, ""):
                params.append((key, value))
    return urlencode(params)
