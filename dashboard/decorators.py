from functools import wraps
from django.shortcuts import redirect
from django.contrib import messages


def admin_required(view_func):
    """Decorator to require staff/superuser access for dashboard views."""
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.error(request, "Please login to access the dashboard.")
            return redirect('/accounts/login/?next=' + request.path)
        if not (request.user.is_staff or request.user.is_superuser):
            messages.error(request, "You do not have permission to access the dashboard.")
            return redirect('home')
        return view_func(request, *args, **kwargs)
    return wrapper
