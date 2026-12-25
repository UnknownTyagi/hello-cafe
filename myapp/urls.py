from django.conf import settings
from django.contrib.staticfiles.views import serve as static_file
from django.urls import path, re_path
from django.views.static import serve as media_file
from django.views.generic import RedirectView
from . import api, views


def cached_media(request, path):
    response = media_file(request, path, document_root=settings.MEDIA_ROOT)
    response['Cache-Control'] = 'max-age=604800'  # browser keeps photos for 7 days
    return response


def cached_static(request, path):
    response = static_file(request, path)
    if path.startswith('img/'):
        response['Cache-Control'] = 'max-age=604800'
    return response


urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('owner/', views.owner_home, name='owner_home'),
    path('owner/staff/', views.owner_staff, name='owner_staff'),
    path('owner/bills/', views.owner_bills, name='owner_bills'),
    path('owner/menu/', views.owner_menu, name='owner_menu'),
    path('owner/raw-materials/', views.owner_materials, name='owner_materials'),
    path('owner/expenses/', views.owner_expenses, name='owner_expenses'),
    path('chef/', views.chef_home, name='chef_home'),
    path('waiter/', views.waiter_home, name='waiter_home'),
    path('customer/', RedirectView.as_view(pattern_name='customer_home'), name='customer_root'),
    path('customer/home/', views.customer_home, name='customer_home'),
    path('customer/specialities/', views.customer_specialities, name='customer_specialities'),
    path('customer/menu/', views.customer_menu, name='customer_menu'),
    path('customer/cafe-logo/', views.customer_logo, name='customer_logo'),
    path('customer/billing/', views.customer_billing, name='customer_billing'),
    path('customer/billing/review/', views.customer_review, name='customer_review'),
    path('api/<str:kind>/', api.save, name='api_save'),
]

# used while developing: start the server with  python manage.py runserver --nostatic
if settings.DEBUG:
    urlpatterns += [
        re_path(r'^media/(?P<path>.*)$', cached_media),
        re_path(r'^static/(?P<path>.*)$', cached_static),
    ]