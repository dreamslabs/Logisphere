from apps.billing.notifications import count_unread_notifications, get_unread_notifications


def billing_notification_context(request):
    user = getattr(request, "user", None)
    if not user or not user.is_authenticated:
        return {}
    return {
        "billing_notifications": get_unread_notifications(user),
        "billing_notification_count": count_unread_notifications(user),
    }
