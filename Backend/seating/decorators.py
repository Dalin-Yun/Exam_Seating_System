from functools import wraps
from django.http import JsonResponse


def role_required(allowed_roles):
    """
    Restricts a view to users whose Profile.role is in `allowed_roles`.

    Usage:
        @role_required(['officer', 'super_admin'])
        def add_or_import_students(request):
            ...

    Returns:
        401 if not logged in
        403 if logged in but role isn't allowed (or no profile exists)
    """
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return JsonResponse(
                    {'status': 'error', 'message': 'Authentication required.'},
                    status=401
                )

            profile = getattr(request.user, 'profile', None)
            if profile is None or profile.role not in allowed_roles:
                return JsonResponse(
                    {'status': 'error', 'message': 'You do not have permission to perform this action.'},
                    status=403
                )

            return view_func(request, *args, **kwargs)
        return _wrapped_view
    return decorator
