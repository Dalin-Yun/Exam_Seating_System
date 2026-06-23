from .models import ActivityLog


def log_activity(user, action, details=""):
    """
    Records an action in the audit trail. Safe to call even if something
    upstream went wrong - never raises, since logging should never break
    the actual request.
    """
    try:
        ActivityLog.objects.create(user=user if user and user.is_authenticated else None,
                                    action=action, details=details)
    except Exception:
        pass
