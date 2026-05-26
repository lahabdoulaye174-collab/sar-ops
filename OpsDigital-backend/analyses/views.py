"""
Vues API CRUD pour le tableau Analyses du laboratoire.
"""
from collections import defaultdict

from django.conf import settings
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.viewsets import ModelViewSet

from config.cache_utils import get_or_set_by_date_range_cache
from .models import AnalyseLaboratoire
from .serializers import (
    AnalyseLaboratoireSerializer,
    AnalyseLaboratoireBulkSerializer,
    aggregate_queryset_to_rows,
)


class AnalyseLaboratoireViewSet(ModelViewSet):
    """
    CRUD pour les lignes du tableau Analyses du laboratoire.
    Une entrée en base = (date, créneau) avec 252 champs (produit × mesure).
    - list avec ?date= : retourne les lignes agrégées (une par mesure, h7/h15/h23 par produit).
    - by-date GET : idem pour une date.
    - bulk-by-date POST : met à jour les 3 entrées (date, h7/h15/h23) à partir des rows.
    """
    queryset = AnalyseLaboratoire.objects.all()
    serializer_class = AnalyseLaboratoireSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        date_param = self.request.query_params.get('date')
        if date_param:
            qs = qs.filter(date=date_param)
        return qs.order_by('date', 'creneau')

    def list(self, request, *args, **kwargs):
        qs = self.filter_queryset(self.get_queryset())
        if request.query_params.get('date'):
            return Response(aggregate_queryset_to_rows(qs))
        serializer = self.get_serializer(qs, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'], url_path='by-date')
    def by_date(self, request):
        """
        GET /api/analyses-laboratoire/by-date/?date=YYYY-MM-DD
        Retourne les lignes agrégées (une par mesure, avec h7/h15/h23 par produit).
        """
        date_param = request.query_params.get('date')
        if not date_param:
            return Response(
                {'error': 'Paramètre "date" (YYYY-MM-DD) requis.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        qs = AnalyseLaboratoire.objects.filter(date=date_param).order_by('creneau')
        return Response(aggregate_queryset_to_rows(qs))

    @action(detail=False, methods=['get'], url_path='by-date-range')
    def by_date_range(self, request):
        """
        GET /api/analyses-laboratoire/by-date-range/?start=YYYY-MM-DD&end=YYYY-MM-DD
        Retourne { "YYYY-MM-DD": [ lignes agrégées ], ... }.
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
                AnalyseLaboratoire.objects.filter(date__gte=start_param, date__lte=end_param)
                .defer('created_at', 'updated_at')
                .order_by('date', 'creneau')
            )
            by_date = defaultdict(list)
            for obj in qs:
                by_date[obj.date.isoformat()].append(obj)
            return {d: aggregate_queryset_to_rows(by_date[d]) for d in by_date}

        result = get_or_set_by_date_range_cache(
            'analyses', start_param, end_param, build,
            ttl=getattr(settings, 'BY_DATE_RANGE_CACHE_TTL', 120),
        )
        return Response(result)

    @action(detail=False, methods=['get'], url_path='export-excel')
    def export_excel(self, request):
        """
        GET /api/analyses-laboratoire/export-excel/?start=YYYY-MM-DD&end=YYYY-MM-DD
        Retourne un fichier .xlsx avec une feuille par jour dans la plage.
        Colonnes : 14 produits × 3 créneaux (7h/15h/23h). Lignes : 18 mesures.
        """
        import io
        import datetime as dt
        from django.http import HttpResponse
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
        from openpyxl.utils import get_column_letter
        from .models import (
            PRODUCT_CHOICES, MEASURE_SLUGS, MEASURE_LABELS, HOUR_KEYS,
        )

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

        product_fields = [p[0] for p in PRODUCT_CHOICES]
        product_display = {p[0]: p[1] for p in PRODUCT_CHOICES}
        creneaux = HOUR_KEYS  # ['h7', 'h15', 'h23']
        creneau_labels = {'h7': '7h', 'h15': '15h', 'h23': '23h'}

        blue_dark, blue_light, white = "1F4E79", "D6E4F0", "FFFFFF"
        thin_side = Side(style='thin', color='BBBBBB')
        border = Border(left=thin_side, right=thin_side, top=thin_side, bottom=thin_side)
        center = Alignment(horizontal='center', vertical='center', wrap_text=True)
        left_align = Alignment(horizontal='left', vertical='center', wrap_text=True)

        nb_data_cols = len(product_fields) * len(creneaux)
        nb_cols = 1 + nb_data_cols  # mesure label + 14 × 3

        def fill_sheet(ws, date_str, data):
            # Row 1: titre
            ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=nb_cols)
            tc = ws.cell(row=1, column=1, value=f"Analyses du laboratoire — {date_str}")
            tc.font = Font(bold=True, size=13, color=white)
            tc.fill = PatternFill(start_color=blue_dark, end_color=blue_dark, fill_type="solid")
            tc.alignment = center
            ws.row_dimensions[1].height = 24

            # Row 2-3: entêtes Mesure (fusionné sur 2 lignes) + produits (fusionné sur 3 cols)
            ws.merge_cells(start_row=2, start_column=1, end_row=3, end_column=1)
            h_cell = ws.cell(row=2, column=1, value='Mesure')
            h_cell.font = Font(bold=True, color=white)
            h_cell.fill = PatternFill(start_color=blue_dark, end_color=blue_dark, fill_type="solid")
            h_cell.alignment = center
            h_cell.border = border

            for p_idx, pf in enumerate(product_fields):
                col_start = 2 + p_idx * len(creneaux)
                col_end = col_start + len(creneaux) - 1
                ws.merge_cells(start_row=2, start_column=col_start, end_row=2, end_column=col_end)
                c = ws.cell(row=2, column=col_start, value=product_display[pf])
                c.font = Font(bold=True, color=white)
                c.fill = PatternFill(start_color=blue_dark, end_color=blue_dark, fill_type="solid")
                c.alignment = center
                c.border = border
                for cr_idx, cr in enumerate(creneaux):
                    col = col_start + cr_idx
                    sub = ws.cell(row=3, column=col, value=creneau_labels[cr])
                    sub.font = Font(bold=True, color=white)
                    sub.fill = PatternFill(start_color=blue_dark, end_color=blue_dark, fill_type="solid")
                    sub.alignment = center
                    sub.border = border

            ws.row_dimensions[2].height = 30
            ws.row_dimensions[3].height = 18

            # Rows 4+: 18 mesures
            for m_idx, slug in enumerate(MEASURE_SLUGS):
                row = 4 + m_idx
                lbl = ws.cell(row=row, column=1, value=MEASURE_LABELS[slug])
                lbl.fill = PatternFill(start_color=blue_light, end_color=blue_light, fill_type="solid")
                lbl.alignment = left_align
                lbl.border = border
                for p_idx, pf in enumerate(product_fields):
                    for cr_idx, cr in enumerate(creneaux):
                        col = 2 + p_idx * len(creneaux) + cr_idx
                        val = data.get((pf, cr), {}).get(slug)
                        c = ws.cell(row=row, column=col, value=val)
                        c.alignment = center
                        c.border = border

            ws.column_dimensions['A'].width = 14
            for j in range(nb_data_cols):
                ws.column_dimensions[get_column_letter(2 + j)].width = 7

        wb = Workbook()
        wb.remove(wb.active)
        current = dt.date.fromisoformat(start_param)
        end = dt.date.fromisoformat(end_param)
        while current <= end:
            date_str = current.isoformat()
            qs = AnalyseLaboratoire.objects.filter(date=date_str)
            data = {}
            for obj in qs:
                data[(obj.product, obj.creneau)] = {slug: getattr(obj, slug) for slug in MEASURE_SLUGS}
            ws = wb.create_sheet(title=date_str)
            fill_sheet(ws, date_str, data)
            current += dt.timedelta(days=1)

        output = io.BytesIO()
        wb.save(output)
        output.seek(0)
        filename = f"analyses_laboratoire_{start_param}_{end_param}.xlsx"
        response = HttpResponse(
            output.read(),
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        )
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response

    @action(detail=False, methods=['post'], url_path='bulk-by-date')
    def bulk_by_date(self, request):
        """
        POST /api/analyses-laboratoire/bulk-by-date/
        Body: { "date": "YYYY-MM-DD", "rows": [ { "property": "...", "essenceLeger": { "h7":"", "h15":"", "h23":"" }, ... }, ... ] }
        """
        serializer = AnalyseLaboratoireBulkSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        aggregated = serializer.save()
        return Response(aggregated, status=status.HTTP_200_OK)
