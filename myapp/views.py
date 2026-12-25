# myapp/views.py

import json

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db import transaction
from django.shortcuts import render, redirect

from . import api
from .decorators import role_required
from .models import Bill, MenuItem, User

# photos from static/img, used when a menu item has no uploaded photo
STATIC_PHOTOS = {
    'Americano': 'Americano.jpg', 'Cappuccino': 'Cappuccino.jpg', 'Cafe Latte': 'Latte.jpg',
    'Cafe Mocha': 'Mocha.jpg', 'Cold Coffee': 'Cold_Coffee.jpg', 'Hot Coco': 'hot_coco.jpg',
    'Black Forest Cake': 'black_forest_cake.jpg', 'Red Velvet Cake': 'red_velvet_cake.jpg',
    'Chocolate Cake': 'chocolate_cake.jpg', 'Brownies': 'brownies.jpg',
    'Sandwich': 'sandwitch.jpg', 'Pasta': 'pasta.jpg',
}


@login_required
def dashboard(request):
    role = request.user.role
    if role == User.Role.ADMIN:
        return redirect('owner_home')
    if role == User.Role.CHEF:
        return redirect('chef_home')
    if role == User.Role.WAITER:
        return redirect('waiter_home')
    return redirect('customer_home')


# ---------------------------------------------------------------- owner (one page per section)
@role_required(User.Role.ADMIN)
def owner_home(request):
    return redirect('owner_staff')


@role_required(User.Role.ADMIN)
def owner_staff(request):
    return render(request, 'owner_ui/staff.html', {'data': api.owner_data('staff')})


@role_required(User.Role.ADMIN)
def owner_bills(request):
    return render(request, 'owner_ui/bills.html', {'data': api.owner_data('bills', 'staff', 'menu')})


@role_required(User.Role.ADMIN)
def owner_menu(request):
    return render(request, 'owner_ui/menu.html', {'data': api.owner_data('menu', 'materials', 'staff')})


@role_required(User.Role.ADMIN)
def owner_materials(request):
    return render(request, 'owner_ui/raw_materials.html', {'data': api.owner_data('menu', 'materials')})


@role_required(User.Role.ADMIN)
def owner_expenses(request):
    return render(request, 'owner_ui/expenses.html', {'data': api.owner_data('expenses')})


# ---------------------------------------------------------------- chef / waiter
@role_required(User.Role.CHEF)
def chef_home(request):
    return render(request, 'chef_ui/home.html', {'data': api.employee_data(request.user)})


@role_required(User.Role.WAITER)
def waiter_home(request):
    return render(request, 'waiter_ui/home.html', {'data': api.employee_data(request.user)})


# ---------------------------------------------------------------- customer
def place_order(request):
    """turn the customer's bill form into a Bill. Prices come from the database."""
    try:
        lines = json.loads(request.POST.get('bill_json') or '[]')
        with transaction.atomic():
            bill = api.checked(Bill(customer=request.user,
                                    customer_name=request.POST.get('name', '').strip(),
                                    customer_phone=request.POST.get('phone', '').strip()))
            for line in lines:
                item = MenuItem.objects.get(name=line['name'], is_available=True)
                if int(line['qty']) > api.items_left(item):
                    raise ValidationError(f'Only {api.items_left(item)} {item.name} left.')
                api.add_lines(bill, [item.name], [line['qty']])
            if not lines:
                raise ValidationError('Add at least one item to the bill first.')
            bill.waiter = api.pick_staff(User.Role.WAITER)
            bill.chef = api.pick_staff(User.Role.CHEF, [line['name'] for line in lines])
            bill.save(update_fields=['waiter', 'chef'])
        request.session['new_bill'] = bill.pk  # its PDF downloads on the next page
        messages.success(request, f'Order confirmed. Bill no. {bill.bill_no}', extra_tags='rate')
        return True
    except ValidationError as e:
        messages.error(request, ' '.join(e.messages))
    except (ValueError, KeyError, TypeError, MenuItem.DoesNotExist):
        messages.error(request, 'Sorry, that order could not be placed.')


def save_rating(request):
    """a customer can rate only their own bill, and only once"""
    try:
        with transaction.atomic():
            bill = Bill.objects.select_for_update().get(
                pk=request.POST['bill'], customer=request.user,
                waiter_rating=None, chef_rating=None)
            if bill.waiter:
                bill.waiter_rating = int(request.POST['waiter_rating'])
                bill.waiter_review = request.POST.get('waiter_review', '').strip()
            if bill.chef:
                bill.chef_rating = int(request.POST['chef_rating'])
                bill.chef_review = request.POST.get('chef_review', '').strip()
            api.checked(bill)
        messages.success(request, 'Thank you for your rating!', extra_tags='rate')
    except (ValidationError, ValueError, KeyError, Bill.DoesNotExist):
        messages.error(request, 'Sorry, that rating could not be saved.', extra_tags='rate')


def menu_context():
    menu = list(MenuItem.objects.filter(is_available=True).order_by('id'))
    for m in menu:
        m.photo_name = 'img/' + STATIC_PHOTOS.get(m.name, 'ending.jpg')
    return {'menu': menu}


@role_required(User.Role.CUSTOMER)
def customer_home(request):
    return render(request, 'customer_ui/home.html')


@role_required(User.Role.CUSTOMER)
def customer_specialities(request):
    specials = MenuItem.objects.filter(is_available=True, is_special=True).order_by('id')
    return render(request, 'customer_ui/specialities.html', {'specials': specials})


@role_required(User.Role.CUSTOMER)
def customer_menu(request):
    return render(request, 'customer_ui/menu.html', menu_context())


@role_required(User.Role.CUSTOMER)
def customer_logo(request):
    return render(request, 'customer_ui/logo.html')


@role_required(User.Role.CUSTOMER)
def customer_billing(request):
    if request.method == 'POST':
        return redirect('customer_review' if place_order(request) else 'customer_billing')
    return render(request, 'customer_ui/billing.html', menu_context())


@role_required(User.Role.CUSTOMER)
def customer_review(request):
    if request.method == 'POST':
        save_rating(request)
        return redirect('customer_review')
    to_rate = (Bill.objects.filter(customer=request.user, waiter_rating=None, chef_rating=None)
    .exclude(status=Bill.Status.CANCELLED)
    .exclude(waiter=None, chef=None)
    .select_related('waiter', 'chef').prefetch_related('items')
    .order_by('-created_at')[:5])
    pk = request.session.pop('new_bill', None)  # pop: PDF downloads only once
    new_bill = api.bill_data(Bill.objects.filter(pk=pk, customer=request.user)) if pk else []
    return render(request, 'customer_ui/review.html', {
        'to_rate': to_rate, 'scores': range(10, 0, -1), 'new_bill': new_bill})