from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from unfold.admin import ModelAdmin, TabularInline

from .models import (Attendance, Bill, BillItem, Expense, Holiday, LeaveRequest,
                     MenuItem, RawMaterial, Recipe, User)

admin.site.site_header = 'Hello Cafe'
admin.site.index_title = 'Cafe management'


# ---------------------------------------------------------------- users
@admin.register(User)
class CustomUserAdmin(UserAdmin, ModelAdmin):
    fieldsets = UserAdmin.fieldsets + (
        ('Cafe', {'fields': ('role', 'phone', 'salary', 'joined_on', 'photo')}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('Cafe', {'fields': ('role', 'phone', 'salary', 'joined_on')}),
    )
    list_display = ['username', 'first_name', 'role', 'phone', 'salary', 'rating', 'is_active']
    list_filter = ['role', 'is_active']
    search_fields = ['username', 'first_name', 'last_name', 'phone']

    @admin.display(description='Avg rating')
    def rating(self, obj):
        return obj.avg_rating() or '-'


# ---------------------------------------------------------------- staff
@admin.register(Attendance)
class AttendanceAdmin(ModelAdmin):
    list_display = ['user', 'date', 'status', 'note']
    list_filter = ['status', 'date', 'user']
    date_hierarchy = 'date'


@admin.register(Holiday)
class HolidayAdmin(ModelAdmin):
    list_display = ['date', 'name']


@admin.register(LeaveRequest)
class LeaveRequestAdmin(ModelAdmin):
    list_display = ['user', 'start_date', 'end_date', 'days', 'status', 'reason']
    list_filter = ['status']
    actions = ['approve', 'reject']

    @admin.action(description='Approve selected leave requests')
    def approve(self, request, queryset):
        queryset.update(status=LeaveRequest.Status.APPROVED)

    @admin.action(description='Reject selected leave requests')
    def reject(self, request, queryset):
        queryset.update(status=LeaveRequest.Status.REJECTED)


# ---------------------------------------------------------------- raw materials
@admin.register(RawMaterial)
class RawMaterialAdmin(ModelAdmin):
    list_display = ['name', 'unit', 'price_per_unit', 'remaining', 'capacity',
                    'left', 'storage', 'used', 'supplier']
    list_editable = ['remaining']
    list_filter = ['storage', 'unit']
    search_fields = ['name', 'supplier']

    @admin.display(description='% left')
    def left(self, obj):
        return f'{obj.percent_left()}%' + ('  LOW' if obj.is_low() else '')

    @admin.display(description='Used in')
    def used(self, obj):
        return ', '.join(obj.used_in()) or '-'


# ---------------------------------------------------------------- menu
class RecipeInline(TabularInline):
    model = Recipe
    extra = 1


@admin.register(MenuItem)
class MenuItemAdmin(ModelAdmin):
    list_display = ['name', 'category', 'price', 'gst_rate', 'with_gst', 'stock',
                    'today', 'month', 'profit', 'is_available', 'is_special']
    list_editable = ['stock', 'is_available', 'is_special']
    list_filter = ['category', 'is_available', 'is_special']
    search_fields = ['name']
    filter_horizontal = ['chefs']
    inlines = [RecipeInline]

    @admin.display(description='Price (with GST)')
    def with_gst(self, obj):
        return obj.price_with_gst()

    @admin.display(description='Orders today')
    def today(self, obj):
        return obj.orders_today()

    @admin.display(description='Orders this month')
    def month(self, obj):
        return obj.orders_this_month()

    @admin.display(description='Profit / item')
    def profit(self, obj):
        return obj.profit_per_item()


# ---------------------------------------------------------------- bills
class BillItemInline(TabularInline):
    model = BillItem
    extra = 1
    fields = ['menu_item', 'qty', 'unit_price', 'gst_rate']


@admin.register(Bill)
class BillAdmin(ModelAdmin):
    list_display = ['bill_no', 'customer_name', 'customer_phone', 'subtotal', 'gst_total',
                    'grand_total', 'waiter', 'chef', 'status', 'created_at']
    list_filter = ['status', 'waiter', 'chef', 'created_at']
    search_fields = ['customer_name', 'customer_phone']
    date_hierarchy = 'created_at'
    inlines = [BillItemInline]

    fieldsets = (
        ('Customer', {'fields': ('customer', 'customer_name', 'customer_phone', 'table_no')}),
        ('Service', {'fields': ('waiter', 'chef', 'status', 'created_at')}),
        ('Reviews', {'fields': (('waiter_rating', 'waiter_review'), ('chef_rating', 'chef_review'))}),
    )


# ---------------------------------------------------------------- expenses
@admin.register(Expense)
class ExpenseAdmin(ModelAdmin):
    list_display = ['item', 'category', 'date', 'quantity', 'price_per_item', 'amount', 'bought_from']
    list_filter = ['category', 'date']
    search_fields = ['item', 'bought_from']
    date_hierarchy = 'date'

    @admin.display(description='Total')
    def amount(self, obj):
        return obj.total()