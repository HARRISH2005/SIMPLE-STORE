from django.contrib import admin
from .models import Sale

@admin.register(Sale)
class SaleAdmin(admin.ModelAdmin):
    list_display = ['order_id', 'product', 'category', 'quantity', 'price', 'total_amount', 'date']
    list_filter = ['category', 'date', 'created_at']
    search_fields = ['order_id', 'product', 'category']
    readonly_fields = ['created_at', 'updated_at', 'total_amount']
    date_hierarchy = 'date'
    ordering = ['-date', '-created_at']
