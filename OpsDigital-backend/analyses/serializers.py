"""
Sérialiseurs pour le tableau Analyses du laboratoire.
Modèle : une entrée = (produit, date, créneau) avec 18 champs mesure (FloatField).
API : format frontend = lignes par mesure, avec produit: { h7, h15, h23 } (chaînes numériques).
"""
from rest_framework import serializers
from .models import (
    AnalyseLaboratoire,
    PRODUCT_FIELD_NAMES,
    PRODUCT_KEYS,
    PRODUCT_FIELD_TO_KEY,
    MEASURE_SLUGS,
    MEASURE_LABELS,
    HOUR_KEYS,
)

# Champs mesure sur le modèle (18 noms)
MESURE_FIELDS = [
    'densite_15', 'tv', 'viscosite', 'flash', 'pi',
    'pct_5', 'pct_10', 'pct_20', 'pct_50', 'pct_90', 'pct_95',
    'pf', 'pct_dist', 'residu', 'congel', 'p_trouble', 'couleur', 'cetane',
]


def _float_to_str(val):
    """Convertit une valeur float/None en chaîne pour le frontend."""
    if val is None:
        return ''
    try:
        return str(float(val))
    except (TypeError, ValueError):
        return ''


def aggregate_queryset_to_rows(queryset):
    """
    Entrées (product, date, creneau) avec 18 mesures → lignes frontend :
    une ligne par mesure, avec pour chaque produit { h7, h15, h23 } (chaînes numériques).
    """
    by_key = {}
    for obj in queryset:
        by_key[(obj.date, obj.product, obj.creneau)] = obj

    dates = sorted({d for d, p, c in by_key.keys()})
    rows = []
    for date in dates:
        for mes in MEASURE_SLUGS:
            row = {
                'id': None,
                'date': date.isoformat(),
                'property': MEASURE_LABELS.get(mes, mes),
                'creneau': None,
            }
            for pfield in PRODUCT_FIELD_NAMES:
                pkey = PRODUCT_FIELD_TO_KEY.get(pfield, pfield)
                row[pkey] = {}
                for creneau in HOUR_KEYS:
                    obj = by_key.get((date, pfield, creneau))
                    row[pkey][creneau] = _float_to_str(getattr(obj, mes, None)) if obj else ''
            first_id = next(
                (by_key[(date, p, c)].id for p in PRODUCT_FIELD_NAMES for c in HOUR_KEYS if (date, p, c) in by_key),
                None
            )
            row['id'] = first_id
            rows.append(row)
    return rows


class AnalyseLaboratoireSerializer(serializers.ModelSerializer):
    """Une entrée = (produit, date, créneau) avec les 18 champs mesure."""

    class Meta:
        model = AnalyseLaboratoire
        fields = ['id', 'product', 'date', 'creneau', 'created_at', 'updated_at'] + MESURE_FIELDS
        read_only_fields = ['created_at', 'updated_at']


MEASURE_LABEL_TO_SLUG = {v: k for k, v in MEASURE_LABELS.items()}


class AnalyseLaboratoireBulkSerializer(serializers.Serializer):
    """Body : date + rows[] (lignes = mesures avec produit: { h7, h15, h23 }). Crée/met à jour 14×3 entrées (produit, date, creneau)."""
    date = serializers.DateField()
    rows = serializers.ListField(child=serializers.DictField(), allow_empty=True)

    def validate_rows(self, value):
        for row in value:
            if not isinstance(row, dict) or not (row.get('property') or '').strip():
                raise serializers.ValidationError('Chaque ligne doit être un objet avec "property".')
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
        for pfield in PRODUCT_FIELD_NAMES:
            for creneau in HOUR_KEYS:
                defaults = {}
                for row in rows_data:
                    prop_label = (row.get('property') or '').strip()
                    mes = MEASURE_LABEL_TO_SLUG.get(prop_label)
                    if mes and mes in MEASURE_SLUGS:
                        pkey = PRODUCT_FIELD_TO_KEY.get(pfield, pfield)
                        hours = row.get(pkey) if isinstance(row.get(pkey), dict) else {}
                        val = hours.get(creneau) if isinstance(hours, dict) else None
                        defaults[mes] = self._parse_float(val)
                AnalyseLaboratoire.objects.update_or_create(
                    product=pfield,
                    date=date,
                    creneau=creneau,
                    defaults=defaults
                )
        qs = AnalyseLaboratoire.objects.filter(date=date).order_by('product', 'creneau')
        return aggregate_queryset_to_rows(qs)
