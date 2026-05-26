"""
Sérialiseurs pour le tableau Mouvement des bacs.
Modèle : une entrée = (date, créneau) avec valeur + bac par produit.
API : format frontend = lignes { hour, values: {...}, bacs: {...} } + liste des types de bacs.
"""
from rest_framework import serializers

from .models import (
    BacType,
    BacTagConfig,
    MouvementBacsPoint,
    PRODUCT_SLUGS,
    SLUG_TO_FRONTEND_KEY,
    FRONTEND_KEY_TO_SLUG,
    HOUR_KEYS,
)


def _get_bac_name(obj, slug):
    """Retourne le nom du bac pour ce slug (ou '' si null)."""
    if obj is None:
        return ''
    bac = getattr(obj, f'{slug}_bac', None)
    return (bac.name if bac else '') or ''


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
    Entrées (date, hour, …produits, …bacs) → lignes frontend :
    une ligne par créneau : { hour, values: {...}, bacs: {...} } (values = chaînes numériques).
    """
    by_hour = {obj.hour: obj for obj in queryset}
    rows = []
    for hour in HOUR_KEYS:
        obj = by_hour.get(hour)
        values = {}
        bacs = {}
        for slug in PRODUCT_SLUGS:
            fkey = SLUG_TO_FRONTEND_KEY[slug]
            values[fkey] = _float_to_str(getattr(obj, slug, None)) if obj else ''
            bacs[fkey] = _get_bac_name(obj, slug)
        rows.append({'hour': hour, 'values': values, 'bacs': bacs})
    return rows


class BacTagConfigSerializer(serializers.ModelSerializer):
    class Meta:
        model = BacTagConfig
        fields = ['id', 'product_slug', 'bac_name', 'ip21_tag', 'order']


class BacTypeSerializer(serializers.ModelSerializer):
    """Sérialiseur pour les types de bacs (liste pour le frontend)."""

    class Meta:
        model = BacType
        fields = ['id', 'name', 'order']


class MouvementBacsPointSerializer(serializers.ModelSerializer):
    """Sérialiseur simple pour le modèle Mouvement des bacs (tous les champs)."""

    class Meta:
        model = MouvementBacsPoint
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at']


class MouvementBacsBulkByDateSerializer(serializers.Serializer):
    """
    Body : date + rows[] (lignes = { hour, values?, bacs? }).
    Met à jour les 6 créneaux pour une date. bacs = { "naphta sesulf": "T 543", ... } (nom du bac).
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
            bacs = row.get('bacs') or {}
            defaults = {}
            for fkey, slug in FRONTEND_KEY_TO_SLUG.items():
                val = values.get(fkey)
                parsed = self._parse_float(val)
                defaults[slug] = parsed
            for fkey, slug in FRONTEND_KEY_TO_SLUG.items():
                bac_name = (bacs.get(fkey) or '').strip()
                if bac_name:
                    bac_type = BacType.objects.filter(name=bac_name).first()
                    defaults[f'{slug}_bac_id'] = bac_type.id if bac_type else None
                else:
                    defaults[f'{slug}_bac_id'] = None
            MouvementBacsPoint.objects.update_or_create(
                date=date,
                hour=hour,
                defaults=defaults,
            )
        qs = MouvementBacsPoint.objects.filter(date=date).order_by('hour')
        return aggregate_queryset_to_rows(qs)
