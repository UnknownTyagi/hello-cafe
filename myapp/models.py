from decimal import Decimal

from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Avg, F, Sum
from django.db.models.functions import Greatest
from django.utils import timezone

TWO = Decimal('0.01')


def money(value):
    """round to 2 decimals"""
    return Decimal(value).quantize(TWO)


# ======================================================================
#  USERS  (owner, chef, waiter, customer all live in this one table)
# ======================================================================
class User(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = 'ADMIN', 'Admin (Owner)'
        CUSTOMER = 'CUSTOMER', 'Customer'
        CHEF = 'CHEF', 'Chef'
        WAITER = 'WAITER', 'Waiter'

    role = models.CharField(max_length=20, choices=Role.choices, default=Role.CUSTOMER)
    phone = models.CharField(max_length=20, blank=True)
    salary = models.DecimalField(max_digits=10, decimal_places=2, default=0,
                                 help_text='Monthly salary (only for chef / waiter)')
    joined_on = models.DateField(null=True, blank=True)
    photo = models.ImageField(upload_to='staff/', blank=True)
    dob = models.DateField(null=True, blank=True)
    address = models.CharField(max_length=200, blank=True)
    id_proof = models.FileField(upload_to='id_proofs/', blank=True)
    salary_paid = models.BooleanField(default=False)

    def save(self, *args, **kwargs):
        # a superuser is always the owner
        if self.is_superuser:
            self.role = self.Role.ADMIN
        super().save(*args, **kwargs)

    # ---------- numbers used by the Staff tables ----------
    @property
    def is_cafe_staff(self):
        return self.role in (self.Role.CHEF, self.Role.WAITER)

    def today_status(self):
        rec = self.attendance.filter(date=timezone.localdate()).first()
        return rec.get_status_display() if rec else 'Not marked'

    def attendance_this_month(self):
        """returns (days present, days marked) for the current month"""
        today = timezone.localdate()
        qs = self.attendance.filter(date__year=today.year, date__month=today.month)
        present = qs.filter(status=Attendance.Status.PRESENT).count()
        half = qs.filter(status=Attendance.Status.HALF).count()
        return present + half * 0.5, qs.count()

    def leave_days_this_month(self):
        today = timezone.localdate()
        return self.attendance.filter(date__year=today.year, date__month=today.month,
                                      status=Attendance.Status.LEAVE).count()

    def _bills(self):
        if self.role == self.Role.WAITER:
            return self.bills_served, 'waiter_rating'
        if self.role == self.Role.CHEF:
            return self.bills_cooked, 'chef_rating'
        return None, None

    def orders_handled(self):
        qs, _ = self._bills()
        return qs.count() if qs is not None else 0

    def avg_rating(self):
        qs, field = self._bills()
        if qs is None:
            return None
        value = qs.exclude(**{field: None}).aggregate(a=Avg(field))['a']
        return round(value, 1) if value is not None else None

    def __str__(self):
        return f'{self.get_full_name() or self.username} ({self.get_role_display()})'


# ======================================================================
#  STAFF: attendance, holidays, leave
# ======================================================================
class Attendance(models.Model):
    class Status(models.TextChoices):
        PRESENT = 'PRESENT', 'Present'
        ABSENT = 'ABSENT', 'Absent'
        LEAVE = 'LEAVE', 'On leave'
        HALF = 'HALF', 'Half day'

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                             related_name='attendance',
                             limit_choices_to={'role__in': ['CHEF', 'WAITER']})
    date = models.DateField(default=timezone.localdate)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PRESENT)
    note = models.CharField(max_length=200, blank=True)

    class Meta:
        unique_together = ('user', 'date')
        ordering = ['-date']

    def __str__(self):
        return f'{self.user.username} - {self.date} - {self.status}'


class Holiday(models.Model):
    """cafe closed (festival, etc.)"""
    date = models.DateField(unique=True)
    name = models.CharField(max_length=100)

    class Meta:
        ordering = ['-date']

    def __str__(self):
        return f'{self.name} ({self.date})'


class LeaveRequest(models.Model):
    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Pending'
        APPROVED = 'APPROVED', 'Approved'
        REJECTED = 'REJECTED', 'Rejected'

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                             related_name='leave_requests',
                             limit_choices_to={'role__in': ['CHEF', 'WAITER']})
    start_date = models.DateField()
    end_date = models.DateField()
    reason = models.CharField(max_length=300, blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    @property
    def days(self):
        return (self.end_date - self.start_date).days + 1

    def __str__(self):
        return f'{self.user.username}: {self.start_date} to {self.end_date} ({self.status})'


# ======================================================================
#  RAW MATERIALS
# ======================================================================
class RawMaterial(models.Model):
    class Unit(models.TextChoices):
        KG = 'kg', 'kg'
        GRAM = 'g', 'gram'
        LITRE = 'l', 'litre'
        ML = 'ml', 'ml'
        PIECE = 'pcs', 'pieces'

    class Storage(models.TextChoices):
        FRIDGE = 'Fridge', 'Fridge'
        FREEZER = 'Freezer', 'Freezer'
        DRY = 'Dry store', 'Dry store'
        SHELF = 'Shelf', 'Shelf'
        COUNTER = 'Counter', 'Counter'

    name = models.CharField(max_length=100, unique=True)
    unit = models.CharField(max_length=5, choices=Unit.choices, default=Unit.KG)
    price_per_unit = models.DecimalField(max_digits=10, decimal_places=2,
                                         help_text='Price per ONE unit, GST included')
    capacity = models.DecimalField(max_digits=10, decimal_places=2,
                                   help_text='Max you can store')
    remaining = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    storage = models.CharField(max_length=20, choices=Storage.choices, default=Storage.DRY)
    supplier = models.CharField(max_length=100, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']

    # ---------- analysis ----------
    def percent_left(self):
        if not self.capacity:
            return 0
        return round(float(self.remaining) / float(self.capacity) * 100)

    def is_low(self):
        return self.percent_left() <= 20

    def stock_value(self):
        return money(self.remaining * self.price_per_unit)

    def used_in(self):
        return [r.menu_item.name for r in self.recipes.select_related('menu_item')]

    def __str__(self):
        return f'{self.name} ({self.unit})'


# ======================================================================
#  MENU
# ======================================================================
class MenuItem(models.Model):
    class Category(models.TextChoices):
        COFFEE = 'COFFEE', 'Hot coffee'
        COLD = 'COLD', 'Cold drinks'
        CAKE = 'CAKE', 'Cakes & sweets'
        FOOD = 'FOOD', 'Snacks & food'
        OTHER = 'OTHER', 'Other'

    name = models.CharField(max_length=100, unique=True)
    category = models.CharField(max_length=10, choices=Category.choices, default=Category.COFFEE)
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to='menu/', blank=True)
    price = models.DecimalField(max_digits=8, decimal_places=2, help_text='Price WITHOUT GST')
    gst_rate = models.DecimalField(max_digits=4, decimal_places=2, default=5,
                                   validators=[MinValueValidator(0), MaxValueValidator(28)])
    stock = models.PositiveIntegerField(default=0, help_text='Items left (goes down when a bill is saved)')
    is_available = models.BooleanField(default=True)
    is_special = models.BooleanField(default=False, help_text='Show in "Our Specialities"')
    chefs = models.ManyToManyField(settings.AUTH_USER_MODEL, blank=True, related_name='menu_items',
                                   limit_choices_to={'role': 'CHEF'})
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['category', 'name']

    def price_with_gst(self):
        return money(self.price * (1 + self.gst_rate / 100))

    def cost_per_item(self):
        total = Decimal('0')
        for r in self.recipe.select_related('material'):
            total += r.quantity * r.material.price_per_unit
        return money(total)

    def profit_per_item(self):
        return money(self.price - self.cost_per_item())

    def orders_today(self):
        n = self.bill_items.filter(bill__created_at__date=timezone.localdate()) \
            .aggregate(n=Sum('qty'))['n']
        return n or 0

    def orders_this_month(self):
        today = timezone.localdate()
        n = self.bill_items.filter(bill__created_at__year=today.year,
                                   bill__created_at__month=today.month) \
            .aggregate(n=Sum('qty'))['n']
        return n or 0

    def __str__(self):
        return self.name


class Recipe(models.Model):
    """how much of a raw material ONE menu item uses"""
    menu_item = models.ForeignKey(MenuItem, on_delete=models.CASCADE, related_name='recipe')
    material = models.ForeignKey(RawMaterial, on_delete=models.PROTECT, related_name='recipes')
    quantity = models.DecimalField(max_digits=8, decimal_places=3,
                                   help_text="In the material's own unit (e.g. 0.018 kg)")

    class Meta:
        unique_together = ('menu_item', 'material')

    def __str__(self):
        return f'{self.menu_item.name}: {self.quantity} {self.material.unit} {self.material.name}'


# ======================================================================
#  BILLS
# ======================================================================
class Bill(models.Model):
    class Status(models.TextChoices):
        PREPARING = 'PREPARING', 'Preparing'
        SERVED = 'SERVED', 'Served'
        PAID = 'PAID', 'Paid'
        CANCELLED = 'CANCELLED', 'Cancelled'

    customer = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                 on_delete=models.SET_NULL, related_name='bills',
                                 limit_choices_to={'role': 'CUSTOMER'})
    customer_name = models.CharField(max_length=100)
    customer_phone = models.CharField(max_length=20, blank=True)
    table_no = models.CharField(max_length=10, blank=True)

    waiter = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                               on_delete=models.SET_NULL, related_name='bills_served',
                               limit_choices_to={'role': 'WAITER'})
    chef = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                             on_delete=models.SET_NULL, related_name='bills_cooked',
                             limit_choices_to={'role': 'CHEF'})

    waiter_rating = models.PositiveSmallIntegerField(null=True, blank=True,
                                                     validators=[MinValueValidator(1), MaxValueValidator(10)])
    waiter_review = models.CharField(max_length=300, blank=True)
    chef_rating = models.PositiveSmallIntegerField(null=True, blank=True,
                                                   validators=[MinValueValidator(1), MaxValueValidator(10)])
    chef_review = models.CharField(max_length=300, blank=True)

    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PREPARING)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ['-created_at']

    @property
    def bill_no(self):
        return f'HC-{self.pk:05d}' if self.pk else 'new'

    def subtotal(self):
        return money(sum((i.line_base() for i in self.items.all()), Decimal('0')))

    def gst_total(self):
        return money(sum((i.line_gst() for i in self.items.all()), Decimal('0')))

    def grand_total(self):
        return money(self.subtotal() + self.gst_total())

    def __str__(self):
        return f'{self.bill_no} - {self.customer_name}'


class BillItem(models.Model):
    bill = models.ForeignKey(Bill, on_delete=models.CASCADE, related_name='items')
    menu_item = models.ForeignKey(MenuItem, null=True, on_delete=models.SET_NULL,
                                  related_name='bill_items')
    name = models.CharField(max_length=100, blank=True, help_text='Filled automatically')
    unit_price = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True,
                                     help_text='Filled automatically from the menu')
    gst_rate = models.DecimalField(max_digits=4, decimal_places=2, null=True, blank=True)
    qty = models.PositiveIntegerField(default=1)

    def line_base(self):
        return (self.unit_price or 0) * self.qty

    def line_gst(self):
        return self.line_base() * (self.gst_rate or 0) / 100

    def line_total(self):
        return money(self.line_base() + self.line_gst())

    def save(self, *args, **kwargs):
        is_new = self.pk is None
        # copy name / price / gst from the menu so old bills never change later
        if self.menu_item_id:
            item = self.menu_item
            self.name = self.name or item.name
            if self.unit_price is None:
                self.unit_price = item.price
            if self.gst_rate is None:
                self.gst_rate = item.gst_rate
        super().save(*args, **kwargs)
        # one new bill line = stock goes down
        if is_new and self.menu_item_id:
            MenuItem.objects.filter(pk=self.menu_item_id).update(
                stock=Greatest(F('stock') - self.qty, 0))
            # and the raw materials are used up
            for r in Recipe.objects.filter(menu_item_id=self.menu_item_id):
                material = RawMaterial.objects.get(pk=r.material_id)
                material.remaining = max(material.remaining - r.quantity * self.qty, Decimal('0'))
                material.save()

    def __str__(self):
        return f'{self.name} x {self.qty}'


# ======================================================================
#  OTHER EXPENSES
# ======================================================================
class Expense(models.Model):
    class Category(models.TextChoices):
        RENT = 'Rent', 'Rent'
        ELECTRICITY = 'Electricity', 'Electricity / Water'
        EQUIPMENT = 'Equipment', 'Equipment'
        MAINTENANCE = 'Maintenance', 'Maintenance'
        CLEANING = 'Cleaning', 'Cleaning'
        MARKETING = 'Marketing', 'Marketing'
        OTHER = 'Other', 'Other'

    item = models.CharField(max_length=120)
    category = models.CharField(max_length=20, choices=Category.choices, default=Category.OTHER)
    date = models.DateField(default=timezone.localdate)
    quantity = models.PositiveIntegerField(default=1)
    price_per_item = models.DecimalField(max_digits=10, decimal_places=2)
    bought_from = models.CharField(max_length=120, blank=True)
    note = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ['-date']

    def total(self):
        return money(self.quantity * self.price_per_item)

    def __str__(self):
        return f'{self.item} ({self.date})'