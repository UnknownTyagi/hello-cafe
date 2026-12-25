from django.contrib.auth.views import redirect_to_login
from django.shortcuts import redirect

from .models import User


class OwnerOnlyAdminMiddleware:
    """Only the owner can open /admin/. Everyone else goes back to their own page."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path == '/admin' or request.path.startswith('/admin/'):
            if not request.user.is_authenticated:
                return redirect_to_login(request.get_full_path())
            if request.user.role != User.Role.ADMIN:
                return redirect('dashboard')
        return self.get_response(request)