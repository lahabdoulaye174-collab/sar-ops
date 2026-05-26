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
from .models import BacType, BacTagConfig, MouvementBacsPoint, FRONTEND_KEY_TO_SLUG
from .serializers import (
    BacTagConfigSerializer,
    BacTypeSerializer,
    MouvementBacsPointSerializer,
    MouvementBacsBulkByDateSerializer,
    aggregate_queryset_to_rows,
)

logger = logging.getLogger(__name__)

# Creneaux horaires Mouvement des bacs
_MOUVEMENT_BACS_HOUR_SLOTS = [
    (0,  '00h'),
    (4,  '04h'),
    (8,  '8h'),
    (12, '12h'),
    (16, '16h'),
    (20, '20h'),
]


def _mouvement_bacs_hour_slot() -> str:
    """Retourne le creneau horaire en cours selon l'heure locale."""
    local_hour = timezone.localtime(timezone.now()).hour
    slot = '20h'
    for start, name in _MOUVEMENT_BACS_HOUR_SLOTS:
        if local_hour >= start:
            slot = name
    return slot


def _build_mouvement_bacs_tag_map() -> dict:
    """Construit {slug: [tag1, tag2, ...]} depuis BacTagConfig (DB)."""
    try:
        configs = BacTagConfig.objects.exclude(ip21_tag='')
        result: dict = {}
        for cfg in configs:
            result.setdefault(cfg.product_slug, []).append(cfg.ip21_tag)
        logger.info(
            "Mouvement des bacs tag map : %d produit(s) avec tags IP21",
            len(result),
        )
        return result
    except Exception as exc:
        logger.warning("Impossible de lire BacTagConfig : %s", exc)
        return {}


def _sync_ip21_to_mouvement_bacs(date_str: str) -> None:
    """
    Lit les valeurs courantes de chaque tag IP21 configure (en base) et les enregistre
    dans le creneau MouvementBacsPoint correspondant a l'heure actuelle,
    uniquement si le champ valeur est encore vide (null).
    Seules les valeurs numeriques sont synchronisees (pas les bacs FK).
    Echoue silencieusement.
    """
    try:
        from ip21_connector import get_current_value
    except ImportError:
        logger.warning("ip21_connector introuvable -- synchronisation IP21 Mouvement des bacs ignoree.")
        return

    slug_to_tags = _build_mouvement_bacs_tag_map()
    if not slug_to_tags:
        return

    current_slot = _mouvement_bacs_hour_slot()
    point = MouvementBacsPoint.objects.filter(date=date_str, hour=current_slot).first()

    slugs_needed = [
        slug for slug in slug_to_tags
        if point is None or getattr(point, slug, None) is None
    ]
    if not slugs_needed:
        return

    updated_fields = []
    for slug in slugs_needed:
        tags = slug_to_tags[slug]
        values = []
        for tag in tags:
            data = get_current_value(tag)
            if data and data.get("value") is not None:
                values.append(data["value"])
                logger.info(
                    "IP21 Mouvement des bacs : tag=%s -> %s += %s",
                    tag, slug, data["value"],
                )
        if values:
            total = sum(values)
            if point is None:
                point, _ = MouvementBacsPoint.objects.get_or_create(
                    date=date_str, hour=current_slot
                )
            setattr(point, slug, total)
            updated_fields.append(slug)
            logger.info(
                "IP21 Mouvement des bacs : %s = %.4f (somme de %d tag(s), creneau %s %s)",
                slug, total, len(values), date_str, current_slot,
            )

    if point is not None and updated_fields:
        point.save(update_fields=updated_fields)


class MouvementBacsPointViewSet(ModelViewSet):
    """
    CRUD pour le tableau Mouvement des bacs.
    Une entrée = (date, créneau) avec valeur + bac par produit.
    - bac-types GET : liste des types de bacs (T 543, T 544, …).
    - by-date GET : retourne [ { hour, values, bacs }, ... ].
    - by-date-range GET : retourne { "YYYY-MM-DD": [ ... ], ... }.
    - bulk-by-date POST : met à jour les 6 créneaux (values + bacs par produit).
    """

    queryset = MouvementBacsPoint.objects.all()
    serializer_class = MouvementBacsPointSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        date_param = self.request.query_params.get('date')
        if date_param:
            qs = qs.filter(date=date_param)
        return qs.select_related(
            'naphta_sesulf_bac', 'kero_s_merox_bac', 'brut_injection_bac', 'brut_bac',
            'butane_bac', 'essence_bac', 'naphta_bac', 'reform_at_bac', 'kero_bac',
            'naphta_charge_bac', 'go_bac', 'go_lourd_bac', 'residu_bac', 'slop_bac', 'go_de_tete_bac',
        ).order_by('date', 'hour')

    @action(detail=False, methods=['get'], url_path='bac-types')
    def bac_types(self, request):
        """
        GET /api/mouvement-des-bacs/bac-types/
        Retourne la liste des types de bacs (id, name, order) pour les sélecteurs.
        """
        qs = BacType.objects.all()
        serializer = BacTypeSerializer(qs, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'], url_path='by-date')
    def by_date(self, request):
        """
        GET /api/mouvement-des-bacs/by-date/?date=YYYY-MM-DD
        Retourne [ { hour: "8h", values: {...}, bacs: {...} }, ... ].
        """
        date_param = request.query_params.get('date')
        if not date_param:
            return Response(
                {'error': 'Paramètre "date" (YYYY-MM-DD) requis.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        today = datetime.date.today().isoformat()
        if date_param == today:
            _sync_ip21_to_mouvement_bacs(date_param)
        qs = MouvementBacsPoint.objects.filter(date=date_param).select_related(
            'naphta_sesulf_bac', 'kero_s_merox_bac', 'brut_injection_bac', 'brut_bac',
            'butane_bac', 'essence_bac', 'naphta_bac', 'reform_at_bac', 'kero_bac',
            'naphta_charge_bac', 'go_bac', 'go_lourd_bac', 'residu_bac', 'slop_bac', 'go_de_tete_bac',
        ).order_by('hour')
        return Response(aggregate_queryset_to_rows(qs))

    @action(detail=False, methods=['get'], url_path='by-date-range')
    def by_date_range(self, request):
        """
        GET /api/mouvement-des-bacs/by-date-range/?start=YYYY-MM-DD&end=YYYY-MM-DD
        Retourne { "YYYY-MM-DD": [ { hour, values, bacs }, ... ], ... }.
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
                MouvementBacsPoint.objects.filter(
                    date__gte=start_param, date__lte=end_param
                )
                .select_related(
                    'naphta_sesulf_bac', 'kero_s_merox_bac', 'brut_injection_bac', 'brut_bac',
                    'butane_bac', 'essence_bac', 'naphta_bac', 'reform_at_bac', 'kero_bac',
                    'naphta_charge_bac', 'go_bac', 'go_lourd_bac', 'residu_bac', 'slop_bac', 'go_de_tete_bac',
                )
                .defer('created_at', 'updated_at')
                .order_by('date', 'hour')
            )
            by_date = defaultdict(list)
            for obj in qs:
                by_date[obj.date.isoformat()].append(obj)
            return {d: aggregate_queryset_to_rows(by_date[d]) for d in sorted(by_date)}

        result = get_or_set_by_date_range_cache(
            'mouvement_des_bacs', start_param, end_param, build,
            ttl=getattr(settings, 'BY_DATE_RANGE_CACHE_TTL', 120),
        )
        return Response(result)

    @action(detail=False, methods=['get'], url_path='export-excel')
    def export_excel(self, request):
        """
        GET /api/mouvement-des-bacs/export-excel/?start=YYYY-MM-DD&end=YYYY-MM-DD
        Retourne un fichier .xlsx avec une feuille par jour dans la plage.
        Lignes : 15 produits. Colonnes : Produit | (Valeur + Bac) × 6 créneaux.
        """
        import io
        import datetime as dt
        from django.http import HttpResponse
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
        from openpyxl.utils import get_column_letter
        from .models import PRODUCT_SLUGS_AND_KEYS, HOUR_KEYS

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

        hours = HOUR_KEYS  # ['8h', '12h', '16h', '20h', '00h', '04h']
        blue_dark, blue_light, white = "1F4E79", "D6E4F0", "FFFFFF"
        thin_side = Side(style='thin', color='BBBBBB')
        border = Border(left=thin_side, right=thin_side, top=thin_side, bottom=thin_side)
        center = Alignment(horizontal='center', vertical='center', wrap_text=True)
        left_align = Alignment(horizontal='left', vertical='center')
        nb_cols = 1 + len(hours) * 2  # Produit + (Valeur + Bac) × 6

        def fill_sheet(ws, date_str, by_hour):
            # Row 1: titre
            ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=nb_cols)
            tc = ws.cell(row=1, column=1, value=f"Mouvement des bacs — {date_str}")
            tc.font = Font(bold=True, size=13, color=white)
            tc.fill = PatternFill(start_color=blue_dark, end_color=blue_dark, fill_type="solid")
            tc.alignment = center
            ws.row_dimensions[1].height = 24

            # Row 2-3: entêtes
            ws.merge_cells(start_row=2, start_column=1, end_row=3, end_column=1)
            prod_h = ws.cell(row=2, column=1, value='Produit')
            prod_h.font = Font(bold=True, color=white)
            prod_h.fill = PatternFill(start_color=blue_dark, end_color=blue_dark, fill_type="solid")
            prod_h.alignment = center
            prod_h.border = border

            for h_idx, h in enumerate(hours):
                col_v = 2 + h_idx * 2
                col_b = col_v + 1
                ws.merge_cells(start_row=2, start_column=col_v, end_row=2, end_column=col_b)
                hc = ws.cell(row=2, column=col_v, value=h)
                hc.font = Font(bold=True, color=white)
                hc.fill = PatternFill(start_color=blue_dark, end_color=blue_dark, fill_type="solid")
                hc.alignment = center
                hc.border = border
                for sub_label, col in [('Valeur', col_v), ('Bac', col_b)]:
                    sc = ws.cell(row=3, column=col, value=sub_label)
                    sc.font = Font(bold=True, color=white)
                    sc.fill = PatternFill(start_color=blue_dark, end_color=blue_dark, fill_type="solid")
                    sc.alignment = center
                    sc.border = border

            ws.row_dimensions[2].height = 18
            ws.row_dimensions[3].height = 15

            # Rows 4+: 15 produits
            for p_idx, (slug, label) in enumerate(PRODUCT_SLUGS_AND_KEYS):
                row = 4 + p_idx
                lbl = ws.cell(row=row, column=1, value=label)
                lbl.fill = PatternFill(start_color=blue_light, end_color=blue_light, fill_type="solid")
                lbl.alignment = left_align
                lbl.border = border
                for h_idx, h in enumerate(hours):
                    col_v = 2 + h_idx * 2
                    col_b = col_v + 1
                    point = by_hour.get(h)
                    val = getattr(point, slug, None) if point else None
                    bac_obj = getattr(point, slug + '_bac', None) if point else None
                    bac_name = bac_obj.name if bac_obj else None
                    vc = ws.cell(row=row, column=col_v, value=val)
                    vc.alignment = center
                    vc.border = border
                    bc = ws.cell(row=row, column=col_b, value=bac_name)
                    bc.alignment = center
                    bc.border = border

            ws.column_dimensions['A'].width = 18
            for j in range(len(hours) * 2):
                ws.column_dimensions[get_column_letter(2 + j)].width = 9

        wb = Workbook()
        wb.remove(wb.active)
        current = dt.date.fromisoformat(start_param)
        end = dt.date.fromisoformat(end_param)
        while current <= end:
            date_str = current.isoformat()
            qs = MouvementBacsPoint.objects.filter(date=date_str).select_related(
                'naphta_sesulf_bac', 'kero_s_merox_bac', 'brut_injection_bac', 'brut_bac',
                'butane_bac', 'essence_bac', 'naphta_bac', 'reform_at_bac', 'kero_bac',
                'naphta_charge_bac', 'go_bac', 'go_lourd_bac', 'residu_bac', 'slop_bac',
                'go_de_tete_bac',
            ).order_by('hour')
            by_hour = {obj.hour: obj for obj in qs}
            ws = wb.create_sheet(title=date_str)
            fill_sheet(ws, date_str, by_hour)
            current += dt.timedelta(days=1)

        output = io.BytesIO()
        wb.save(output)
        output.seek(0)
        filename = f"mouvement_des_bacs_{start_param}_{end_param}.xlsx"
        response = HttpResponse(
            output.read(),
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        )
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response

    @action(detail=False, methods=['post'], url_path='bulk-by-date')
    def bulk_by_date(self, request):
        """
        POST /api/mouvement-des-bacs/bulk-by-date/
        Body: { "date": "YYYY-MM-DD", "rows": [ { "hour": "8h", "values": {...}, "bacs": {...} }, ... ] }
        """
        serializer = MouvementBacsBulkByDateSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        aggregated = serializer.save()
        return Response(aggregated, status=status.HTTP_200_OK)


class BacTagConfigViewSet(ModelViewSet):
    """
    CRUD pour la configuration bac → tag IP21 (Mouvement des bacs).

    GET    /api/bac-tag-configs/           → liste toutes les configs
    POST   /api/bac-tag-configs/           → crée une entrée
    PUT    /api/bac-tag-configs/{id}/      → met à jour
    DELETE /api/bac-tag-configs/{id}/      → supprime
    POST   /api/bac-tag-configs/bulk-save/ → upsert en masse
    """
    queryset = BacTagConfig.objects.all()
    serializer_class = BacTagConfigSerializer

    @action(detail=False, methods=['post'], url_path='bulk-save')
    def bulk_save(self, request):
        """
        Upsert en masse.
        Body: [ { "product_slug": "...", "bac_name": "...", "ip21_tag": "...", "order": 0 }, ... ]
        """
        items = request.data
        if not isinstance(items, list):
            return Response(
                {'error': 'Le corps doit être une liste.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        saved = []
        errors = []
        for i, item in enumerate(items):
            existing = BacTagConfig.objects.filter(
                product_slug=item.get('product_slug', ''),
                bac_name=item.get('bac_name', ''),
            ).first()
            serializer = (
                BacTagConfigSerializer(existing, data=item)
                if existing else
                BacTagConfigSerializer(data=item)
            )
            if not serializer.is_valid():
                errors.append({'index': i, 'errors': serializer.errors})
                continue
            saved.append(BacTagConfigSerializer(serializer.save()).data)

        if errors:
            return Response(
                {'errors': errors, 'saved': saved},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(saved, status=status.HTTP_200_OK)
