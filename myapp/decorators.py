from functools import wraps
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect


def role_required(role):
    def decorator(view):
        @login_required
        @wraps(view)
        def wrapper(request, *args, **kwargs):
            if request.user.role == role:
                return view(request, *args, **kwargs)
            return redirect('dashboard')

        return wrapper

    return decorator