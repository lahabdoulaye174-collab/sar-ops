from django.contrib import admin

from .models import ReformateurPoint


@admin.register(ReformateurPoint)
class ReformateurPointAdmin(admin.ModelAdmin):
    list_display = ('date', 'hour')
    list_filter = ('date', 'hour')
    search_fields = ('date', 'hour')
