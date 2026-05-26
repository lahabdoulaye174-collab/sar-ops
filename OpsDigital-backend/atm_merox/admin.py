from django.contrib import admin

from .models import AtmMeroxPoint


@admin.register(AtmMeroxPoint)
class AtmMeroxPointAdmin(admin.ModelAdmin):
    list_display = ('date', 'hour')
    list_filter = ('date', 'hour')
    search_fields = ('date', 'hour')
