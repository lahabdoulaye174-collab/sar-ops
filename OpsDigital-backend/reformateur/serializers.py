"""
Sérialiseurs pour le tableau Réformateur catalytique.
Modèle : une entrée = (date, créneau) avec un champ par indicateur.
API : format frontend = lignes par créneau { hour, values: { "prétraitement_20FI 011 Charge HDT": "...", ... } }.
"""
from rest_framework import serializers

from .models import (
    ReformateurPoint,
    INDICATOR_SLUGS,
    INDICATOR_LABELS,
    HOUR_KEYS,
)


def _slug_to_frontend_key(slug):
    """Construit la clé frontend (category_label) à partir du slug."""
    label = INDICATOR_LABELS.get(slug, slug)
    prefix = 'prétraitement_' if slug.startswith('pretraitement_') else 'réactionnelle_'
    return prefix + label


SLUG_TO_FRONTEND_KEY = {slug: _slug_to_frontend_key(slug) for slug in INDICATOR_SLUGS}
FRONTEND_KEY_TO_SLUG = {v: k for k, v in SLUG_TO_FRONTEND_KEY.items()}


def _float_to_str(val):
    """Convertit une valeur float/None en chaîne pour le frontend (graphiques)."""
    if val is None:
        return ''
    try:
        return str(float(val))
    except (TypeError, ValueError):
        return ''


def aggregate_queryset_to_rows(queryset):
    """
    Entrées (date, hour, …indicateurs) → lignes frontend :
    une ligne par créneau, avec values = { "prétraitement_20FI 011 Charge HDT": "123.45", ... } (chaînes numériques).
    """
    by_hour = {obj.hour: obj for obj in queryset}
    rows = []
    for hour in HOUR_KEYS:
        obj = by_hour.get(hour)
        values = {}
        for slug in INDICATOR_SLUGS:
            fkey = SLUG_TO_FRONTEND_KEY[slug]
            values[fkey] = _float_to_str(getattr(obj, slug, None)) if obj else ''
        rows.append({'hour': hour, 'values': values})
    return rows


class ReformateurPointSerializer(serializers.ModelSerializer):
    """Sérialiseur simple pour le modèle Réformateur (tous les champs)."""

    class Meta:
        model = ReformateurPoint
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at']


class ReformateurBulkByDateSerializer(serializers.Serializer):
    """
    Body : date + rows[] (lignes = { hour, values }).
    Met à jour les 6 entrées (date, h7/h11/h15/h19/h23/h3) à partir des rows.
    """
    date = serializers.DateField()
    rows = serializers.ListField(child=serializers.DictField(), allow_empty=True)

    def validate_rows(self, value):
        for row in value:
            if not isinstance(row, dict) or 'hour' not in row:
                raise serializers.ValidationError('Chaque ligne doit être un objet avec "hour".')
            if 'values' not in row or not isinstance(row.get('values'), dict):
                raise serializers.ValidationError('Chaque ligne doit avoir "values" (objet).')
        return value

    @staticmethod
    def _parse_float(val):
        """Accepte uniquement les nombres (float). Retourne None si invalide."""
        if val is None:
            return None
        if isinstance(val, (int, float)) and not isinstance(val, bool):
            return float(val)
        s = (val.strip() if isinstance(val, str) else str(val).strip()) or None
        if s is None:
            return None
        s = s.replace(',', '.')
        try:
            return float(s)
        except ValueError:
            return None

    def save(self, **kwargs):
        date = self.validated_data['date']
        rows_data = self.validated_data['rows']
        by_hour = {r['hour']: r for r in rows_data if isinstance(r.get('values'), dict)}
        for hour in HOUR_KEYS:
            row = by_hour.get(hour, {})
            values = row.get('values') or {}
            defaults = {}
            for fkey, slug in FRONTEND_KEY_TO_SLUG.items():
                val = values.get(fkey)
                parsed = self._parse_float(val)
                defaults[slug] = parsed
            ReformateurPoint.objects.update_or_create(
                date=date,
                hour=hour,
                defaults=defaults,
            )
        qs = ReformateurPoint.objects.filter(date=date).order_by('hour')
        return aggregate_queryset_to_rows(qs)
