import random
from datetime import timedelta
from decimal import Decimal as D

from django.conf import settings
from django.core.files import File
from django.core.management.base import BaseCommand
from django.utils import timezone

from myapp.models import (Attendance, Bill, BillItem, Expense, Holiday, MenuItem,
                          RawMaterial, Recipe, User)

# name: (unit, price per unit incl GST, capacity, remaining, storage)
MATERIALS = {
    'Coffee beans': ('kg', 1200, 20, 12, 'Dry store'),
    'Milk': ('l', 60, 40, 25, 'Fridge'),
    'Sugar': ('kg', 45, 25, 15, 'Dry store'),
    'Chocolate syrup': ('l', 300, 10, 6, 'Shelf'),
    'Cocoa powder': ('kg', 600, 8, 3, 'Dry store'),
    'Matcha powder': ('kg', 3500, 2, 1, 'Dry store'),
    'Flour': ('kg', 40, 50, 30, 'Dry store'),
    'Eggs': ('pcs', 7, 180, 90, 'Fridge'),
    'Butter': ('kg', 520, 10, 4, 'Fridge'),
    'Cream': ('l', 250, 10, 2, 'Fridge'),
    'Bread': ('pcs', 6, 100, 60, 'Counter'),
    'Cheese': ('kg', 450, 8, 5, 'Fridge'),
    'Pasta': ('kg', 130, 20, 12, 'Dry store'),
    'Ice': ('kg', 8, 40, 30, 'Freezer'),
}

# name: (category, price WITHOUT gst, special?, {material: qty used per item})
MENU = {
    'Cappuccino': ('COFFEE', 140, True, {'Coffee beans': .018, 'Milk': .15, 'Sugar': .01}),
    'Cafe Latte': ('COFFEE', 160, True, {'Coffee beans': .018, 'Milk': .22, 'Sugar': .01}),
    'Americano': ('COFFEE', 120, True, {'Coffee beans': .018, 'Sugar': .008}),
    'Cafe Mocha': ('COFFEE', 190, True, {'Coffee beans': .018, 'Milk': .18, 'Chocolate syrup': .03}),
    'Cold Coffee': ('COLD', 180, True, {'Coffee beans': .018, 'Milk': .2, 'Ice': .1, 'Sugar': .02}),
    'Matcha': ('COLD', 210, False, {'Matcha powder': .004, 'Milk': .2, 'Ice': .1}),
    'Hot Coco': ('COFFEE', 170, False, {'Cocoa powder': .02, 'Milk': .2, 'Sugar': .015}),
    'Black Forest Cake': ('CAKE', 220, False,
                          {'Flour': .06, 'Eggs': 1, 'Butter': .03, 'Cream': .05, 'Cocoa powder': .01}),
    'Red Velvet Cake': ('CAKE', 240, False, {'Flour': .06, 'Eggs': 1, 'Butter': .03, 'Cream': .05}),
    'Chocolate Cake': ('CAKE', 200, False, {'Flour': .06, 'Eggs': 1, 'Butter': .03, 'Cocoa powder': .015}),
    'Brownies': ('CAKE', 150, False, {'Flour': .04, 'Eggs': 1, 'Butter': .03, 'Cocoa powder': .015}),
    'Sandwich': ('FOOD', 130, False, {'Bread': 2, 'Cheese': .04, 'Butter': .01}),
    'Pasta': ('FOOD', 250, False, {'Pasta': .12, 'Cheese': .03, 'Cream': .05}),
}

# name: (photo in static/img, description)
DETAILS = {
    'Cappuccino': ('Cappuccino.jpg', 'Double espresso with steamed milk and a thick layer of foam.'),
    'Cafe Latte': ('Latte.jpg', 'Smooth espresso with plenty of silky steamed milk.'),
    'Americano': ('Americano.jpg', 'A bold double shot topped up with hot water.'),
    'Cafe Mocha': ('Mocha.jpg', 'Espresso with dark chocolate and steamed milk.'),
    'Cold Coffee': ('Cold_Coffee.jpg', 'Espresso blended cold with chilled milk and froth.'),
    'Matcha': ('ending.jpg', 'Japanese green tea whisked with cold milk.'),
    'Hot Coco': ('hot_coco.jpg', 'Warm, creamy cocoa.'),
    'Black Forest Cake': ('black_forest_cake.jpg', 'Chocolate sponge, cream and cherries.'),
    'Red Velvet Cake': ('red_velvet_cake.jpg', 'Soft red sponge with cream frosting.'),
    'Chocolate Cake': ('chocolate_cake.jpg', 'Rich, moist chocolate cake.'),
    'Brownies': ('brownies.jpg', 'Fudgy chocolate brownies.'),
    'Sandwich': ('sandwitch.jpg', 'Toasted bread with cheese and butter.'),
    'Pasta': ('pasta.jpg', 'Creamy cheese pasta.'),
}


class Command(BaseCommand):
    help = 'Fill the database with demo data (safe to run more than once).'

    def handle(self, *args, **opts):
        today = timezone.localdate()

        for name, (unit, price, cap, rem, store) in MATERIALS.items():
            RawMaterial.objects.update_or_create(
                name=name, defaults=dict(unit=unit, price_per_unit=price, capacity=cap,
                                         remaining=rem, storage=store))

        for name, (cat, price, special, recipe) in MENU.items():
            item, _ = MenuItem.objects.update_or_create(
                name=name, defaults=dict(category=cat, price=price, gst_rate=5,
                                         is_special=special, stock=50, is_available=True))
            for mat, qty in recipe.items():
                Recipe.objects.update_or_create(
                    menu_item=item, material=RawMaterial.objects.get(name=mat),
                    defaults={'quantity': D(str(qty))})

        # menu photos and descriptions (only where still empty)
        for name, (photo, text) in DETAILS.items():
            item = MenuItem.objects.get(name=name)
            item.description = item.description or text
            path = settings.BASE_DIR / 'static' / 'img' / photo
            if not item.image and path.exists():
                with path.open('rb') as f:
                    item.image.save(photo, File(f), save=False)
            item.save()

        def make_user(username, role, salary=0, phone='', old=None):
            # rename the earlier demo account (chef1 -> chef01) so its history stays
            if old and not User.objects.filter(username=username).exists():
                User.objects.filter(username=old).update(username=username)
            user, created = User.objects.get_or_create(
                username=username,
                defaults=dict(role=role, salary=salary, phone=phone,
                              joined_on=today - timedelta(days=200)))
            user.first_name, user.last_name = username, ''
            if role == User.Role.ADMIN:
                user.is_staff = user.is_superuser = True
            user.set_password('demo12345')  # demo only - change later!
            user.save()
            return user

        make_user('owner01', User.Role.ADMIN)
        chef1 = make_user('chef01', User.Role.CHEF, 22000, '9000000001', 'chef1')
        chef2 = make_user('chef02', User.Role.CHEF, 20000, '9000000002', 'chef2')
        waiter1 = make_user('waiter01', User.Role.WAITER, 15000, '9000000003', 'waiter1')
        waiter2 = make_user('waiter02', User.Role.WAITER, 15000, '9000000004', 'waiter2')
        customer1 = make_user('customer01', User.Role.CUSTOMER, 0, '9000000005', 'customer1')
        make_user('customer02', User.Role.CUSTOMER, 0, '9000000006')

        for item in MenuItem.objects.all():
            item.chefs.set([chef1, chef2])

        Holiday.objects.get_or_create(date=today + timedelta(days=10), defaults={'name': 'Festival'})

        for staff in (chef1, chef2, waiter1, waiter2):
            for back in range(0, 7):
                day = today - timedelta(days=back)
                Attendance.objects.get_or_create(
                    user=staff, date=day,
                    defaults={'status': random.choice(['PRESENT'] * 5 + ['ABSENT', 'LEAVE'])})

        for item, cat, qty, price, shop in [
            ('Shop rent', 'Rent', 1, 18000, 'Landlord'),
            ('Electricity bill', 'Electricity', 1, 4200, 'Power company'),
            ('Espresso machine service', 'Maintenance', 1, 3500, 'Barista Tools'),
            ('Cleaning supplies', 'Cleaning', 5, 250, 'Local store'),
        ]:
            Expense.objects.get_or_create(item=item, defaults=dict(
                category=cat, quantity=qty, price_per_item=price, bought_from=shop))

        if not Bill.objects.exists():
            menu = list(MenuItem.objects.all())
            for n in range(1, 9):
                bill = Bill.objects.create(
                    customer_name=f'Customer {n}', customer_phone=f'98000000{n:02d}',
                    waiter=random.choice([waiter1, waiter2]), chef=random.choice([chef1, chef2]),
                    waiter_rating=random.randint(3, 5), waiter_review='Nice service',
                    chef_rating=random.randint(3, 5), chef_review='Tasty',
                    status=Bill.Status.PAID,
                    created_at=timezone.now() - timedelta(hours=n * 5))
                for m in random.sample(menu, 3):
                    BillItem.objects.create(bill=bill, menu_item=m, qty=random.randint(1, 3))

        # old bills without a waiter / chef get one
        for bill in Bill.objects.filter(waiter=None):
            bill.waiter = random.choice([waiter1, waiter2])
            bill.save(update_fields=['waiter'])
        for bill in Bill.objects.filter(chef=None):
            bill.chef = random.choice([chef1, chef2])
            bill.save(update_fields=['chef'])

        # one unrated bill, so the rating screen can be tried
        if not Bill.objects.filter(customer=customer1).exists():
            bill = Bill.objects.create(customer=customer1, customer_name='customer01',
                                       waiter=waiter1, chef=chef1, status=Bill.Status.PAID)
            BillItem.objects.create(bill=bill, menu_item=MenuItem.objects.get(name='Cappuccino'), qty=1)

        self.stdout.write(
            self.style.SUCCESS(
                'Demo data ready. Logins: owner01, chef01-02, waiter01-02, customer01-02. Password: demo12345'))