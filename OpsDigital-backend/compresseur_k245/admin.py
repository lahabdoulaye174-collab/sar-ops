from django.contrib import admin

from .models import CompresseurK245Point


@admin.register(CompresseurK245Point)
class CompresseurK245PointAdmin(admin.ModelAdmin):
    list_display = ('date', 'hour')
    list_filter = ('date', 'hour')
    search_fields = ('date', 'hour')
