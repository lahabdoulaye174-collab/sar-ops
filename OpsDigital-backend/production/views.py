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
from .models import ProductionPoint, FRONTEND_KEY_TO_SLUG
from .serializers import (
    ProductionPointSerializer,
    ProductionBulkByDateSerializer,
    aggregate_queryset_to_rows,
)

logger = logging.getLogger(__name__)

# Créneaux horaires triés (début de créneau en heure locale)
_HOUR_SLOTS = [
    (3,  'h3'),
    (7,  'h7'),
    (11, 'h11'),
    (15, 'h15'),
    (19, 'h19'),
    (23, 'h23'),
]


def _current_hour_slot() -> str:
    """Retourne le créneau horaire en cours selon l'heure locale (Europe/Paris)."""
    local_hour = timezone.localtime(timezone.now()).hour
    slot = 'h23'  # fallback : minuit–3h → h23
    for start, name in _HOUR_SLOTS:
        if local_hour >= start:
            slot = name
    return slot


def _build_production_tag_map() -> dict:
    """Construit {ip21_tag: [slugs]} depuis la table Ip21TagConfig (DB)."""
    try:
        from tags_ip21.models import Ip21TagConfig
        configs = Ip21TagConfig.objects.filter(
            feuille_id='production-valeur-electricite',
            source='ip21',
        ).exclude(ip21_tag='')
        result: dict = {}
        for cfg in configs:
            slug = FRONTEND_KEY_TO_SLUG.get(cfg.field_key)
            if slug:
                result.setdefault(cfg.ip21_tag, []).append(slug)
            else:
                logger.warning(
                    "Production tag map : field_key=%r ne correspond à aucune clé connue. "
                    "Exemples de clés attendues : %s",
                    cfg.field_key,
                    list(FRONTEND_KEY_TO_SLUG.keys())[:3],
                )
        logger.info("Production tag map : %d tag(s) IP21 configuré(s) → %s", len(result), list(result.keys()))
        return result
    except Exception as exc:
        logger.warning("Impossible de lire les tags IP21 Production depuis la DB : %s", exc)
        return {}


def _sync_ip21_to_production(date_str: str) -> None:
    """
    Lit les valeurs courantes de chaque tag IP21 configuré (en base) et les enregistre
    dans le créneau ProductionPoint correspondant à l'heure actuelle,
    uniquement si le champ est encore vide (null).
    Échoue silencieusement : n'interrompt jamais la requête en cours.
    """
    try:
        from ip21_connector import get_current_value
    except ImportError:
        logger.warning("ip21_connector introuvable — synchronisation IP21 Production ignorée.")
        return

    tag_to_field = _build_production_tag_map()
    if not tag_to_field:
        return

    current_slot = _current_hour_slot()
    # Creneau 'h23' execute apres minuit (0h-2h) : la donnee appartient au jour precedent.
    now_local = timezone.localtime(timezone.now())
    effective_date = (
        (now_local.date() - datetime.timedelta(days=1)).isoformat()
        if now_local.hour < _HOUR_SLOTS[0][0]
        else date_str
    )

    # On ne récupère le point qu'une seule fois
    point = ProductionPoint.objects.filter(date=effective_date, hour=current_slot).first()

    # Vérifie si tous les champs IP21 sont déjà renseignés pour ce créneau
    fields_needed = [
        field for field_list in tag_to_field.values()
        for field in field_list
        if point is None or getattr(point, field, None) is None
    ]
    if not fields_needed:
        return  # Rien à mettre à jour

    updated_fields = []
    for tag, field_list in tag_to_field.items():
        needed = [f for f in field_list if f in fields_needed]
        if not needed:
            continue
        data = get_current_value(tag)
        if data and data.get("value") is not None:
            if point is None:
                point, _ = ProductionPoint.objects.get_or_create(
                    date=effective_date, hour=current_slot
                )
            for field in needed:
                setattr(point, field, data["value"])
                updated_fields.append(field)
                logger.info(
                    "IP21 Production : tag=%s → %s=%s (créneau %s %s)",
                    tag, field, data["value"], effective_date, current_slot,
                )

    if point is not None and updated_fields:
        point.save(update_fields=updated_fields)


class ProductionPointViewSet(ModelViewSet):
    """
    CRUD pour le tableau Production.
    Une entrée = (date, créneau) avec une valeur par colonne.
    - by-date GET : retourne les lignes agrégées [ { hour, values }, ... ].
    - bulk-by-date POST : met à jour les 6 créneaux pour une date à partir des rows.
    """

    queryset = ProductionPoint.objects.all()
    serializer_class = ProductionPointSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        date_param = self.request.query_params.get('date')
        if date_param:
            qs = qs.filter(date=date_param)
        return qs.order_by('date', 'hour')

    @action(detail=False, methods=['get'], url_path='by-date')
    def by_date(self, request):
        """
        GET /api/production/by-date/?date=YYYY-MM-DD
        Retourne [ { hour, values: { "FO D349_30LJ002": "...", ... } }, ... ].
        Pour la date du jour, remplit automatiquement les champs IP21 manquants.
        """
        date_param = request.query_params.get('date')
        if not date_param:
            return Response(
                {'error': 'Paramètre "date" (YYYY-MM-DD) requis.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        today = datetime.date.today().isoformat()
        if date_param == today:
            _sync_ip21_to_production(date_param)

        qs = ProductionPoint.objects.filter(date=date_param).order_by('hour')
        return Response(aggregate_queryset_to_rows(qs))

    @action(detail=False, methods=['get'], url_path='by-date-range')
    def by_date_range(self, request):
        """
        GET /api/production/by-date-range/?start=YYYY-MM-DD&end=YYYY-MM-DD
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
                ProductionPoint.objects.filter(date__gte=start_param, date__lte=end_param)
                .defer('created_at', 'updated_at')
                .order_by('date', 'hour')
            )
            by_date = defaultdict(list)
            for obj in qs:
                by_date[obj.date.isoformat()].append(obj)
            return {d: aggregate_queryset_to_rows(by_date[d]) for d in by_date}

        result = get_or_set_by_date_range_cache(
            'production', start_param, end_param, build,
            ttl=getattr(settings, 'BY_DATE_RANGE_CACHE_TTL', 120),
        )
        return Response(result)

    @action(detail=False, methods=['get'], url_path='export-excel')
    def export_excel(self, request):
        """
        GET /api/production/export-excel/?start=YYYY-MM-DD&end=YYYY-MM-DD
        Retourne un fichier .xlsx avec une feuille par jour dans la plage.
        """
        import io
        import datetime
        from django.http import HttpResponse
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
        from openpyxl.utils import get_column_letter
        from .models import COLUMN_FRONTEND_KEYS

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

        hours = ['h3', 'h7', 'h11', 'h15', 'h19', 'h23']
        hour_labels = {'h3': '3h', 'h7': '7h', 'h11': '11h', 'h15': '15h', 'h19': '19h', 'h23': '23h'}

        # Reconstruire les catégories depuis COLUMN_FRONTEND_KEYS
        categories: list[dict] = []
        seen: dict[str, list[str]] = {}
        for fkey in COLUMN_FRONTEND_KEYS:
            cat, sub = fkey.split('_', 1)
            if cat not in seen:
                seen[cat] = []
                categories.append({'category': cat, 'subRows': seen[cat]})
            seen[cat].append(sub)

        # Styles réutilisables
        blue_dark = "1F4E79"
        blue_light = "D6E4F0"
        white = "FFFFFF"
        thin_side = Side(style='thin', color='BBBBBB')
        border = Border(left=thin_side, right=thin_side, top=thin_side, bottom=thin_side)
        center = Alignment(horizontal='center', vertical='center', wrap_text=True)
        left_align = Alignment(horizontal='left', vertical='center')
        nb_cols = 2 + len(hours)

        def fill_sheet(ws, date_str, by_hour):
            # Titre
            ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=nb_cols)
            tc = ws.cell(row=1, column=1, value=f"Production Valeur/Électricité — {date_str}")
            tc.font = Font(bold=True, size=13, color=white)
            tc.fill = PatternFill(start_color=blue_dark, end_color=blue_dark, fill_type="solid")
            tc.alignment = center
            ws.row_dimensions[1].height = 24
            # En-têtes
            for col, label in enumerate(['Catégorie', 'Paramètre'] + [hour_labels[h] for h in hours], start=1):
                c = ws.cell(row=2, column=col, value=label)
                c.font = Font(bold=True, color=white)
                c.fill = PatternFill(start_color=blue_dark, end_color=blue_dark, fill_type="solid")
                c.alignment = center
                c.border = border
            ws.row_dimensions[2].height = 18
            # Données
            current_row = 3
            for cat_data in categories:
                cat = cat_data['category']
                sub_rows = cat_data['subRows']
                start_merge = current_row
                for sub in sub_rows:
                    fkey = f"{cat}_{sub}"
                    cat_cell = ws.cell(row=current_row, column=1, value=cat)
                    cat_cell.font = Font(bold=True)
                    cat_cell.fill = PatternFill(start_color=blue_light, end_color=blue_light, fill_type="solid")
                    cat_cell.alignment = center
                    cat_cell.border = border
                    sub_cell = ws.cell(row=current_row, column=2, value=sub)
                    sub_cell.alignment = left_align
                    sub_cell.border = border
                    for i, h in enumerate(hours):
                        val_str = by_hour.get(h, {}).get(fkey, '')
                        val = float(val_str) if val_str else None
                        c = ws.cell(row=current_row, column=3 + i, value=val)
                        c.alignment = center
                        c.border = border
                    current_row += 1
                if len(sub_rows) > 1:
                    ws.merge_cells(start_row=start_merge, start_column=1, end_row=current_row - 1, end_column=1)
            # Largeurs
            ws.column_dimensions['A'].width = 24
            ws.column_dimensions['B'].width = 42
            for i in range(len(hours)):
                ws.column_dimensions[get_column_letter(3 + i)].width = 10

        # Construire le classeur
        wb = Workbook()
        wb.remove(wb.active)  # retirer la feuille vide par défaut

        current = datetime.date.fromisoformat(start_param)
        end = datetime.date.fromisoformat(end_param)
        while current <= end:
            date_str = current.isoformat()
            qs = ProductionPoint.objects.filter(date=date_str).order_by('hour')
            rows = aggregate_queryset_to_rows(qs)
            by_hour = {r['hour']: r['values'] for r in rows}
            # Titre de feuille : "2025-03-25" (31 chars max pour Excel)
            ws = wb.create_sheet(title=date_str)
            fill_sheet(ws, date_str, by_hour)
            current += datetime.timedelta(days=1)

        output = io.BytesIO()
        wb.save(output)
        output.seek(0)

        filename = f"production_{start_param}_{end_param}.xlsx"
        response = HttpResponse(
            output.read(),
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        )
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response

    @action(detail=False, methods=['post'], url_path='bulk-by-date')
    def bulk_by_date(self, request):
        """
        POST /api/production/bulk-by-date/
        Body: { "date": "YYYY-MM-DD", "rows": [ { "hour": "h7", "values": { ... } }, ... ] }
        """
        serializer = ProductionBulkByDateSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        aggregated = serializer.save()
        return Response(aggregated, status=status.HTTP_200_OK)
