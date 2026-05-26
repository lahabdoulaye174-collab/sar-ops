from django.contrib import admin

from .models import ProductionPoint


@admin.register(ProductionPoint)
class ProductionPointAdmin(admin.ModelAdmin):
    list_display = ('date', 'hour')
    list_filter = ('date', 'hour')
    search_fields = ('date', 'hour')
