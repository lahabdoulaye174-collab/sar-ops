"""
API pour lire et ecrire les parametres de configuration des tableaux (ordre des colonnes, etc.).
GET  /api/table-settings/?feuille_id=reformateur-catalytique  -> { key: value, ... }
POST /api/table-settings/save/                                -> body { feuille_id, settings: {key: value,...} }

API pour les renommages globaux (feuilles, categories, champs).
GET  /api/renommage/       -> { feuilleNames: {}, categoryNames: {}, fieldNames: {} }
POST /api/renommage/save/  -> body { feuilleNames, categoryNames, fieldNames }
"""
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from .models import TableSetting

_RENOMMAGE_FEUILLE_ID = '__renommage__'
_RENOMMAGE_KEY = 'config'
_RENOMMAGE_DEFAULT = {'feuilleNames': {}, 'categoryNames': {}, 'fieldNames': {}}


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_settings(request):
    feuille_id = request.query_params.get('feuille_id')
    if not feuille_id:
        return Response({'error': 'Parametre feuille_id requis.'}, status=status.HTTP_400_BAD_REQUEST)
    qs = TableSetting.objects.filter(feuille_id=feuille_id)
    return Response({obj.key: obj.value for obj in qs})


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def save_settings(request):
    feuille_id = request.data.get('feuille_id')
    settings_data = request.data.get('settings')
    if not feuille_id or not isinstance(settings_data, dict):
        return Response({'error': 'feuille_id et settings (objet) requis.'}, status=status.HTTP_400_BAD_REQUEST)
    for key, value in settings_data.items():
        TableSetting.objects.update_or_create(
            feuille_id=feuille_id,
            key=key,
            defaults={'value': value},
        )
    return Response({'ok': True})


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_renommage(request):
    try:
        obj = TableSetting.objects.get(feuille_id=_RENOMMAGE_FEUILLE_ID, key=_RENOMMAGE_KEY)
        return Response(obj.value)
    except TableSetting.DoesNotExist:
        return Response(_RENOMMAGE_DEFAULT)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def save_renommage(request):
    data = request.data
    if not isinstance(data, dict):
        return Response({'error': 'Objet JSON attendu.'}, status=status.HTTP_400_BAD_REQUEST)
    config = {
        'feuilleNames': data.get('feuilleNames', {}),
        'categoryNames': data.get('categoryNames', {}),
        'fieldNames': data.get('fieldNames', {}),
    }
    TableSetting.objects.update_or_create(
        feuille_id=_RENOMMAGE_FEUILLE_ID,
        key=_RENOMMAGE_KEY,
        defaults={'value': config},
    )
    return Response({'ok': True})
