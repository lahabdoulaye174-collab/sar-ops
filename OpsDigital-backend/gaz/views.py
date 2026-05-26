import datetime
import logging
from collections import defaultdict

from django.conf import settings
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.viewsets import ModelViewSet

from config.cache_utils import get_or_set_by_date_range_cache
from .models import GazPoint
from .serializers import (
    GazPointSerializer,
    GazBulkByDateSerializer,
    aggregate_queryset_to_rows,
)

logger = logging.getLogger(__name__)

# Mapping field_key frontend -> slug DB
_GAZ_FIELD_KEY_TO_SLUG = {
    'gaz_c105': 'c105',
    'gaz_c261': 'c261',
    'gaz_c106': 'c106',
}

# Creneaux horaires Gaz
_GAZ_HOUR_SLOTS = [
    (3,  '03h'),
    (7,  '7h'),
    (11, '11h'),
    (15, '15h'),
    (19, '19h'),
    (23, '23h'),
]


def _gaz_hour_slot() -> str:
    """Retourne le creneau horaire en cours selon l'heure locale."""
    local_hour = timezone.localtime(timezone.now()).hour
    slot = '23h'
    for start, name in _GAZ_HOUR_SLOTS:
        if local_hour >= start:
            slot = name
    return slot


def _build_gaz_tag_map() -> dict:
    """Construit {ip21_tag: [slugs]} depuis la table Ip21TagConfig (DB)."""
    try:
        from tags_ip21.models import Ip21TagConfig
        configs = Ip21TagConfig.objects.filter(
            feuille_id='gaz',
            source='ip21',
        ).exclude(ip21_tag='')
        result: dict = {}
        for cfg in configs:
            slug = _GAZ_FIELD_KEY_TO_SLUG.get(cfg.field_key)
            if slug:
                result.setdefault(cfg.ip21_tag, []).append(slug)
            else:
                logger.warning(
                    "Gaz tag map : field_key=%r ne correspond a aucune cle connue.",
                    cfg.field_key,
                )
        logger.info("Gaz tag map : %d tag(s) IP21 configure(s) -> %s", len(result), list(result.keys()))
        return result
    except Exception as exc:
        logger.warning("Impossible de lire les tags IP21 Gaz depuis la DB : %s", exc)
        return {}


def _sync_ip21_to_gaz(date_str: str) -> None:
    """
    Lit les valeurs courantes de chaque tag IP21 configure (en base) et les enregistre
    dans le creneau GazPoint correspondant a l'heure actuelle,
    uniquement si le champ est encore vide (null).
    Echoue silencieusement.
    """
    try:
        from ip21_connector import get_current_value
    except ImportError:
        logger.warning("ip21_connector introuvable -- synchronisation IP21 Gaz ignoree.")
        return

    tag_to_field = _build_gaz_tag_map()
    if not tag_to_field:
        return

    current_slot = _gaz_hour_slot()
    # Creneau '23h' execute apres minuit (0h-2h) : la donnee appartient au jour precedent.
    now_local = timezone.localtime(timezone.now())
    effective_date = (
        (now_local.date() - datetime.timedelta(days=1)).isoformat()
        if now_local.hour < _GAZ_HOUR_SLOTS[0][0]
        else date_str
    )
    point = GazPoint.objects.filter(date=effective_date, hour=current_slot).first()

    fields_needed = [
        field for field_list in tag_to_field.values()
        for field in field_list
        if point is None or getattr(point, field, None) is None
    ]
    if not fields_needed:
        return

    updated_fields = []
    for tag, field_list in tag_to_field.items():
        needed = [f for f in field_list if f in fields_needed]
        if not needed:
            continue
        data = get_current_value(tag)
        if data and data.get("value") is not None:
            if point is None:
                point, _ = GazPoint.objects.get_or_create(
                    date=effective_date, hour=current_slot
                )
            for field in needed:
                setattr(point, field, data["value"])
                updated_fields.append(field)
                logger.info(
                    "IP21 Gaz : tag=%s -> %s=%s (creneau %s %s)",
                    tag, field, data["value"], effective_date, current_slot,
                )

    if point is not None and updated_fields:
        point.save(update_fields=updated_fields)


class GazPointViewSet(ModelViewSet):
    """
    CRUD pour le tableau Gaz.
    Une entrée = (date, créneau) avec c105, c261, c106.
    - by-date GET : retourne les lignes agrégées [ { hour, values }, ... ].
    - bulk-by-date POST : met à jour les 6 créneaux pour une date à partir des rows.
    """

    queryset = GazPoint.objects.all()
    serializer_class = GazPointSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        date_param = self.request.query_params.get('date')
        if date_param:
            qs = qs.filter(date=date_param)
        return qs.order_by('date', 'hour')

    @action(detail=False, methods=['get'], url_path='by-date')
    def by_date(self, request):
        """
        GET /api/gaz/by-date/?date=YYYY-MM-DD
        Retourne [ { hour, values: { c105, c261, c106 } }, ... ].
        """
        date_param = request.query_params.get('date')
        if not date_param:
            return Response(
                {'error': 'Paramètre "date" (YYYY-MM-DD) requis.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        today = datetime.date.today().isoformat()
        if date_param == today:
            _sync_ip21_to_gaz(date_param)
        qs = GazPoint.objects.filter(date=date_param).order_by('hour')
        return Response(aggregate_queryset_to_rows(qs))

    @action(detail=False, methods=['get'], url_path='by-date-range')
    def by_date_range(self, request):
        """
        GET /api/gaz/by-date-range/?start=YYYY-MM-DD&end=YYYY-MM-DD
        Retourne { "YYYY-MM-DD": [ { hour, values }, ... ], ... }.
        """
        start_param = request.query_params.get('start')
        end_param = request.query_params.get('end')
        if not start_param or not end_param:
            return Response(
                {'error': 'Paramètres "start" et "end" (YYYY-MM-DD) requis.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if start_param > end_param:
            return Response(
                {'error': 'La date "start" doit être <= "end".'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        def build():
            qs = (
                GazPoint.objects.filter(date__gte=start_param, date__lte=end_param)
                .defer('created_at', 'updated_at')
                .order_by('date', 'hour')
            )
            by_date = defaultdict(list)
            for obj in qs:
                by_date[obj.date.isoformat()].append(obj)
            return {d: aggregate_queryset_to_rows(by_date[d]) for d in by_date}

        result = get_or_set_by_date_range_cache(
            'gaz', start_param, end_param, build,
            ttl=getattr(settings, 'BY_DATE_RANGE_CACHE_TTL', 120),
        )
        return Response(result)

    @action(detail=False, methods=['get'], url_path='export-excel')
    def export_excel(self, request):
        """
        GET /api/gaz/export-excel/?start=YYYY-MM-DD&end=YYYY-MM-DD
        Retourne un fichier .xlsx avec une feuille par jour dans la plage.
        """
        import io
        import datetime as dt
        from django.http import HttpResponse
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
        from .models import HOUR_KEYS, COLUMN_KEYS

        start_param = request.query_params.get('start')
        end_param = request.query_params.get('end')
        if not start_param or not end_param:
            return Response(
                {'error': 'Paramètres "start" et "end" (YYYY-MM-DD) requis.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if start_param > end_param:
            return Response(
                {'error': '"start" doit être <= "end".'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        col_labels = {'c105': 'LPG C 105', 'c261': 'LPG C 261', 'c106': 'C4 C 106'}

        blue_dark, blue_light, white = "1F4E79", "D6E4F0", "FFFFFF"
        thin_side = Side(style='thin', color='BBBBBB')
        border = Border(left=thin_side, right=thin_side, top=thin_side, bottom=thin_side)
        center = Alignment(horizontal='center', vertical='center')
        nb_cols = 1 + len(COLUMN_KEYS)

        def fill_sheet(ws, date_str, by_hour):
            ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=nb_cols)
            tc = ws.cell(row=1, column=1, value=f"Gaz — {date_str}")
            tc.font = Font(bold=True, size=13, color=white)
            tc.fill = PatternFill(start_color=blue_dark, end_color=blue_dark, fill_type="solid")
            tc.alignment = center
            ws.row_dimensions[1].height = 24
            for col, label in enumerate(['Heure'] + [col_labels[k] for k in COLUMN_KEYS], start=1):
                c = ws.cell(row=2, column=col, value=label)
                c.font = Font(bold=True, color=white)
                c.fill = PatternFill(start_color=blue_dark, end_color=blue_dark, fill_type="solid")
                c.alignment = center
                c.border = border
            ws.row_dimensions[2].height = 18
            for row_idx, hour in enumerate(HOUR_KEYS, start=3):
                h_cell = ws.cell(row=row_idx, column=1, value=hour)
                h_cell.font = Font(bold=True)
                h_cell.fill = PatternFill(start_color=blue_light, end_color=blue_light, fill_type="solid")
                h_cell.alignment = center
                h_cell.border = border
                for col_idx, key in enumerate(COLUMN_KEYS, start=2):
                    val_str = by_hour.get(hour, {}).get(key, '')
                    val = float(val_str) if val_str else None
                    c = ws.cell(row=row_idx, column=col_idx, value=val)
                    c.alignment = center
                    c.border = border
            ws.column_dimensions['A'].width = 10
            ws.column_dimensions['B'].width = 16
            ws.column_dimensions['C'].width = 16
            ws.column_dimensions['D'].width = 16

        wb = Workbook()
        wb.remove(wb.active)
        current = dt.date.fromisoformat(start_param)
        end = dt.date.fromisoformat(end_param)
        while current <= end:
            date_str = current.isoformat()
            qs = GazPoint.objects.filter(date=date_str).order_by('hour')
            rows = aggregate_queryset_to_rows(qs)
            by_hour = {r['hour']: r['values'] for r in rows}
            ws = wb.create_sheet(title=date_str)
            fill_sheet(ws, date_str, by_hour)
            current += dt.timedelta(days=1)

        output = io.BytesIO()
        wb.save(output)
        output.seek(0)
        filename = f"gaz_{start_param}_{end_param}.xlsx"
        response = HttpResponse(
            output.read(),
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        )
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response

    @action(detail=False, methods=['post'], url_path='bulk-by-date')
    def bulk_by_date(self, request):
        """
        POST /api/gaz/bulk-by-date/
        Body: { "date": "YYYY-MM-DD", "rows": [ { "hour": "7h", "values": { "c105": "", "c261": "", "c106": "" } }, ... ] }
        """
        serializer = GazBulkByDateSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        aggregated = serializer.save()
        return Response(aggregated, status=status.HTTP_200_OK)
