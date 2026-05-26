from django.contrib import admin

from .models import GazPoint


@admin.register(GazPoint)
class GazPointAdmin(admin.ModelAdmin):
    list_display = ('date', 'hour', 'c105', 'c261', 'c106')
    list_filter = ('date', 'hour')
    search_fields = ('date', 'hour')
