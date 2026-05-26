from django.contrib import admin

from .models import CompresseurK244Point


@admin.register(CompresseurK244Point)
class CompresseurK244PointAdmin(admin.ModelAdmin):
    list_display = ('date', 'hour')
    list_filter = ('date', 'hour')
    search_fields = ('date', 'hour')
