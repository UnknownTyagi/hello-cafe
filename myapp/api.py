"""Database <-> JavaScript. *_data() send data to the page, save() receives changes."""
from datetime import date, datetime, time
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.http import require_POST

from .models import (Attendance, Bill, BillItem, Expense, Holiday, LeaveRequest,
                     MenuItem, RawMaterial, Recipe, User)

STATUS = {'PRESENT': 'Present', 'HALF': 'Present', 'LEAVE': 'Leave', 'ABSENT': 'Absent'}


def name_of(u):
    return (u.get_full_name() or u.username) if u else ''


def month_records(u):
    today = timezone.localdate()
    return u.attendance.filter(date__year=today.year, date__month=today.month)


def ratings_of(u):
    """how many customers gave 1, 2 ... 10"""
    field = 'chef_rating' if u.role == User.Role.CHEF else 'waiter_rating'
    qs = u.bills_cooked if u.role == User.Role.CHEF else u.bills_served
    values = list(qs.values_list(field, flat=True))
    return [values.count(n) for n in range(1, 11)]


def pick_staff(role, items=()):
    """the free-est chef / waiter: not on leave, fewest bills today.
    For chefs, prefer the ones who can make the ordered items."""
    today = timezone.localdate()
    people = User.objects.filter(role=role, is_active=True)
    working = people.exclude(attendance__date=today, attendance__status__in=['LEAVE', 'ABSENT'])
    people = working if working.exists() else people
    if role == User.Role.CHEF and items:
        skilled = people.filter(menu_items__name__in=items).distinct()
        people = skilled if skilled.exists() else people
    field = 'chef' if role == User.Role.CHEF else 'waiter'
    return min(people, default=None,
               key=lambda u: (Bill.objects.filter(**{field: u}, created_at__date=today).count(), u.id))


# ---------------------------------------------------------------- page data
def staff_data():
    out = []
    for u in User.objects.filter(role__in=['CHEF', 'WAITER'], is_active=True).order_by('id'):
        marks = [STATUS[a.status] for a in month_records(u)]
        today = u.attendance.filter(date=timezone.localdate()).first()
        out.append({
            'id': u.id, 'name': name_of(u), 'username': u.username, 'role': u.get_role_display(),
            'today': STATUS[today.status] if today else 'Not marked',
            'present': marks.count('Present'), 'leave': marks.count('Leave'),
            'absent': marks.count('Absent'), 'salary': float(u.salary), 'paid': u.salary_paid,
            'orders': u.orders_handled(), 'ratings': ratings_of(u),
            'phone': u.phone, 'dob': u.dob.isoformat() if u.dob else '', 'address': u.address,
            'photo': {'url': u.photo.url} if u.photo else None,
            'doc': {'url': u.id_proof.url, 'name': u.id_proof.name.split('/')[-1]} if u.id_proof else None,
        })
    return out


def bill_data(bills=None):
    bills = Bill.objects.all() if bills is None else bills
    return [{
        'id': b.id, 'date': timezone.localtime(b.created_at).date().isoformat(),
        'name': b.customer_name, 'phone': b.customer_phone,
        'items': [[i.name, float(i.unit_price or 0), i.qty, float(i.gst_rate or 0)] for i in b.items.all()],
        'waiter': b.waiter_id or '', 'waiterName': name_of(b.waiter), 'wr': b.waiter_rating or '',
        'chef': b.chef_id or '', 'chefName': name_of(b.chef), 'cr': b.chef_rating or '',
        'wrv': b.waiter_review, 'crv': b.chef_review,
    } for b in bills.select_related('waiter', 'chef').prefetch_related('items').order_by('created_at')]


def items_left(m):
    recipe = m.recipe.all()
    if not recipe:
        return m.stock
    return min(int(r.material.remaining // r.quantity) if r.quantity > 0 else 0 for r in recipe)


def menu_data():
    return [{
        'id': m.id, 'name': m.name, 'category': m.category, 'special': m.is_special,
        'chefs': [name_of(c) for c in m.chefs.all()], 'chefIds': [c.id for c in m.chefs.all()],
        'price': float(m.price_with_gst()), 'gst': float(m.gst_rate), 'left': items_left(m),
        'stock': m.stock, 'today': m.orders_today(), 'month': m.orders_this_month(),
        'profit': float(m.profit_per_item()),
        'uses': {str(r.material_id): float(r.quantity) for r in m.recipe.all()},
    } for m in MenuItem.objects.prefetch_related('recipe__material', 'chefs').order_by('id')]


def material_data():
    return [{
        'id': r.id, 'name': r.name, 'unit': r.unit, 'price': float(r.price_per_unit),
        'remaining': float(r.remaining), 'capacity': float(r.capacity), 'storage': r.storage,
    } for r in RawMaterial.objects.all()]


def expense_data():
    return [{'id': x.id, 'date': x.date.isoformat(), 'name': x.item, 'category': x.category,
             'qty': x.quantity, 'price': float(x.price_per_item), 'vendor': x.bought_from}
            for x in Expense.objects.order_by('date', 'id')]


def owner_data(*parts):
    """only build the data a page asks for, e.g. owner_data('staff')"""
    builders = {'staff': staff_data, 'bills': bill_data, 'menu': menu_data,
                'materials': material_data, 'expenses': expense_data}
    data = {name: builders[name]() for name in parts}
    if 'expenses' in parts:
        data['categories'] = list(Expense.Category.values)
    return data


def employee_data(u):
    """chef / waiter page: only the logged-in person"""
    records = {a.date.isoformat(): STATUS[a.status].lower() for a in u.attendance.all()}
    return {'me': [{
        'name': name_of(u), 'today': records.get(timezone.localdate().isoformat(), 'not marked').title(),
        'paid': u.salary_paid, 'records': records, 'ratings': ratings_of(u),
        'leaves': [{'from': l.start_date.isoformat(), 'to': l.end_date.isoformat(), 'reason': l.reason,
                    'status': l.get_status_display()} for l in u.leave_requests.all()],
    }], 'holidays': {h.date.isoformat(): h.name for h in Holiday.objects.all()}}


# ---------------------------------------------------------------- saving
def number(value):
    n = Decimal(value or '0')
    if not n.is_finite() or n < 0:
        raise ValidationError('Numbers cannot be negative.')
    return n


def checked(obj):
    obj.full_clean()
    obj.save()
    return obj


def save_staff(p, files, pk):
    u = User.objects.get(pk=pk, role__in=['CHEF', 'WAITER']) if pk else User()
    u.username = p['username'].strip()
    u.first_name, _, u.last_name = p['name'].strip().partition(' ')
    u.role = {'Chef': 'CHEF', 'Waiter': 'WAITER'}[p['role']]
    u.phone, u.address, u.dob = p['phone'], p['address'], p['dob'] or None
    u.salary, u.salary_paid = number(p['salary']), p['paid'] == 'Paid'
    if p.get('password'):
        u.set_password(p['password'])
    elif not pk:
        raise ValidationError('Give a password so this person can log in.')
    if not pk:
        u.joined_on = timezone.localdate()
    if files.get('photo'):
        u.photo = files['photo']
    if files.get('doc'):
        u.id_proof = files['doc']
    checked(u)
    codes = {'Present': 'PRESENT', 'Leave': 'LEAVE', 'Absent': 'ABSENT'}
    if p['today'] in codes:
        today = u.attendance.filter(date=timezone.localdate()).first()
        if not today or STATUS[today.status] != p['today']:
            Attendance.objects.update_or_create(user=u, date=timezone.localdate(),
                                                defaults={'status': codes[p['today']]})


def restock(bill):
    """give the materials back before a bill is changed or deleted"""
    for line in bill.items.all():
        item = line.menu_item
        if not item:
            continue
        item.refresh_from_db()
        item.stock += line.qty
        item.save(update_fields=['stock'])
        for r in item.recipe.all():
            material = RawMaterial.objects.get(pk=r.material_id)
            material.remaining += r.quantity * line.qty
            material.save()


def add_lines(bill, names, qtys, old=None):
    old = old or {}
    if not names:
        raise ValidationError('Add at least one item.')
    for item_name, qty in zip(names, qtys):
        qty = int(qty)
        if qty < 1:
            raise ValidationError('Quantity must be 1 or more.')
        item = MenuItem.objects.filter(name=item_name).first()
        price, gst = old.get(item_name, (None, None))  # keep the old price on edited bills
        if item is None and price is None:
            raise ValidationError(f'{item_name} is not on the menu.')
        BillItem.objects.create(bill=bill, menu_item=item, name=item_name, qty=qty,
                                unit_price=price, gst_rate=gst)


def save_bill(p, files, pk):
    b = Bill.objects.get(pk=pk) if pk else Bill(status=Bill.Status.PAID)
    old = {i.name: (i.unit_price, i.gst_rate) for i in b.items.all()} if pk else {}
    b.customer_name, b.customer_phone = p['name'].strip(), p['phone'].strip()
    b.waiter = User.objects.get(pk=p['waiter'], role='WAITER') if p['waiter'] else None
    b.chef = User.objects.get(pk=p['chef'], role='CHEF') if p['chef'] else None
    b.waiter_rating = int(p['wr']) if p['wr'] else None
    b.chef_rating = int(p['cr']) if p['cr'] else None
    if not pk:  # left empty on a new bill: fill automatically
        b.waiter = b.waiter or pick_staff(User.Role.WAITER)
        b.chef = b.chef or pick_staff(User.Role.CHEF, p.getlist('item'))
    day = date.fromisoformat(p['date'])
    if not pk or timezone.localtime(b.created_at).date() != day:
        now = timezone.localtime().time() if day == timezone.localdate() else time(12)
        b.created_at = timezone.make_aware(datetime.combine(day, now))
    checked(b)
    if pk:
        restock(b)
        b.items.all().delete()
    add_lines(b, p.getlist('item'), p.getlist('qty'), old)


def save_menu(p, files, pk):
    m = MenuItem.objects.get(pk=pk) if pk else MenuItem()
    m.name, m.category = p['name'].strip(), p['category']
    m.gst_rate = number(p['gst'])
    m.price = (number(p['price']) * 100 / (100 + m.gst_rate)).quantize(Decimal('0.01'))
    m.stock = int(number(p['stock']))
    m.is_special = 'special' in p
    if files.get('image'):
        m.image = files['image']
    checked(m)
    m.chefs.set(User.objects.filter(pk__in=p.getlist('chefs'), role='CHEF'))
    m.recipe.all().delete()
    for material, per in zip(p.getlist('mat'), p.getlist('per')):
        if material and number(per) > 0:
            checked(Recipe(menu_item=m, material_id=int(material), quantity=number(per)))


def save_material(p, files, pk):
    r = RawMaterial.objects.get(pk=pk) if pk else RawMaterial()
    r.name, r.unit, r.storage = p['name'].strip(), p['unit'], p['storage']
    r.price_per_unit, r.remaining = number(p['price']), number(p['qty'])
    r.capacity = number(p['capacity'])
    if r.remaining > r.capacity:
        raise ValidationError('Remaining cannot be more than total storage.')
    checked(r)
    for m in MenuItem.objects.all():
        per = number(p.get(f'use{m.id}'))
        if per > 0:
            Recipe.objects.update_or_create(menu_item=m, material=r, defaults={'quantity': per})
        else:
            Recipe.objects.filter(menu_item=m, material=r).delete()


def save_expense(p, files, pk):
    x = Expense.objects.get(pk=pk) if pk else Expense()
    x.item, x.category, x.date = p['name'].strip(), p['category'], p['date']
    x.quantity, x.price_per_item = int(number(p['qty'])), number(p['price'])
    x.bought_from = p['vendor'].strip()
    checked(x)


def delete(kind, pk):
    if kind == 'staff':
        # keep old bills: just switch the account off
        User.objects.filter(pk=pk, role__in=['CHEF', 'WAITER']).update(is_active=False)
    elif kind == 'bill':
        b = Bill.objects.get(pk=pk)
        restock(b)
        b.delete()
    elif kind == 'material':
        Recipe.objects.filter(material_id=pk).delete()
        RawMaterial.objects.get(pk=pk).delete()
    else:
        {'menu': MenuItem, 'expense': Expense}[kind].objects.get(pk=pk).delete()


SAVERS = {'staff': save_staff, 'bill': save_bill, 'menu': save_menu,
          'material': save_material, 'expense': save_expense}


@require_POST
def save(request, kind):
    u = request.user
    if not u.is_authenticated:
        return JsonResponse({'error': 'Please log in again.'}, status=401)
    allowed = (u.role in ('CHEF', 'WAITER')) if kind == 'leave' else (u.role == 'ADMIN' and kind in SAVERS)
    if not allowed:
        return JsonResponse({'error': 'Not allowed.'}, status=403)
    p = request.POST
    try:
        with transaction.atomic():
            if kind == 'leave':
                leave = LeaveRequest(user=u, start_date=date.fromisoformat(p['from']),
                                     end_date=date.fromisoformat(p['to']), reason=p['reason'])
                if leave.end_date < leave.start_date:
                    raise ValidationError('The "To" date cannot be before the "From" date.')
                checked(leave)
            elif p.get('action') == 'delete':
                delete(kind, int(p['id']))
            else:
                SAVERS[kind](p, request.FILES, int(p['id']) if p.get('id') else None)
    except ValidationError as e:
        return JsonResponse({'error': ' '.join(e.messages)}, status=400)
    except (IntegrityError, ValueError, KeyError, ArithmeticError, LookupError) as e:
        return JsonResponse({'error': f'Could not save: {e}'}, status=400)
    except Exception as e:
        if e.__class__.__name__ == 'DoesNotExist':
            return JsonResponse({'error': 'That record no longer exists.'}, status=400)
        raise
    return JsonResponse({'ok': True})