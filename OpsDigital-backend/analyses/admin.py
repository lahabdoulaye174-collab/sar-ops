from django.contrib import admin

from .models import AnalyseLaboratoire


# Champs des 18 mesures (pour le formulaire add/change)
MESURE_FIELDS = [
    'densite_15', 'tv', 'viscosite', 'flash', 'pi',
    'pct_5', 'pct_10', 'pct_20', 'pct_50', 'pct_90', 'pct_95',
    'pf', 'pct_dist', 'residu', 'congel', 'p_trouble', 'couleur', 'cetane',
]


@admin.register(AnalyseLaboratoire)
class AnalyseLaboratoireAdmin(admin.ModelAdmin):
    list_display = ('product', 'date', 'creneau', 'updated_at')
    list_filter = ('product', 'date', 'creneau')
    date_hierarchy = 'date'
    search_fields = ('product',)

    fieldsets = (
        (None, {
            'fields': ('product', 'date', 'creneau'),
            'description': 'Choisissez le produit, la date et l\'heure du prélèvement (7h, 15h ou 23h).',
        }),
        ('Mesures analysées', {
            'fields': MESURE_FIELDS,
            'description': 'Saisissez les valeurs pour : densité à 15°, tv, viscosité, flash, pi, 5%, 10%, 20%, 50%, 90%, 95%, pf, %dist, résidu, congel, p° trouble, couleur, cétane.',
        }),
        ('Horodatage', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',),
        }),
    )
    readonly_fields = ('created_at', 'updated_at')

    def get_changeform_initial_data(self, request):
        initial = super().get_changeform_initial_data(request)
        if request.GET.get('product'):
            initial['product'] = request.GET.get('product')
        return initial
