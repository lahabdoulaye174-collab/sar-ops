from django.contrib import admin
from .models import BacType, MouvementBacsPoint


# Paires (champ valeur, champ bac) pour afficher côte à côte dans l’admin
PRODUCT_FIELDS = [
    ('naphta sesulf', 'naphta_sesulf', 'naphta_sesulf_bac'),
    ('kero S merox', 'kero_s_merox', 'kero_s_merox_bac'),
    ('brut injection', 'brut_injection', 'brut_injection_bac'),
    ('brut', 'brut', 'brut_bac'),
    ('butane', 'butane', 'butane_bac'),
    ('essence', 'essence', 'essence_bac'),
    ('naphta', 'naphta', 'naphta_bac'),
    ('reform AT', 'reform_at', 'reform_at_bac'),
    ('kéro', 'kero', 'kero_bac'),
    ('naphta charge', 'naphta_charge', 'naphta_charge_bac'),
    ('go', 'go', 'go_bac'),
    ('go lourd', 'go_lourd', 'go_lourd_bac'),
    ('résidu', 'residu', 'residu_bac'),
    ('slop', 'slop', 'slop_bac'),
    ('go de tete', 'go_de_tete', 'go_de_tete_bac'),
]


@admin.register(BacType)
class BacTypeAdmin(admin.ModelAdmin):
    list_display = ('name', 'order', 'created_at')
    ordering = ('order', 'name')
    search_fields = ('name',)


@admin.register(MouvementBacsPoint)
class MouvementBacsPointAdmin(admin.ModelAdmin):
    list_display = ('date', 'hour', 'updated_at')
    list_filter = ('date', 'hour')
    search_fields = ('date',)
    ordering = ('-date', 'hour')
    autocomplete_fields = [
        'naphta_sesulf_bac', 'kero_s_merox_bac', 'brut_injection_bac', 'brut_bac',
        'butane_bac', 'essence_bac', 'naphta_bac', 'reform_at_bac', 'kero_bac',
        'naphta_charge_bac', 'go_bac', 'go_lourd_bac', 'residu_bac', 'slop_bac', 'go_de_tete_bac',
    ]

    fieldsets = [
        (None, {'fields': ['date', 'hour']}),
    ] + [
        (label, {'fields': [value_field, bac_field], 'classes': ['product-bac-pair']})
        for label, value_field, bac_field in PRODUCT_FIELDS
    ] + [
        (None, {'fields': ['created_at', 'updated_at'], 'classes': ['collapse']}),
    ]

    readonly_fields = ('created_at', 'updated_at')

    class Media:
        css = {'all': ['mouvement_des_bacs/admin_product_bac.css']}
