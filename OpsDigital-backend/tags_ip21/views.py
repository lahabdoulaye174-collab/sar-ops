from rest_framework import status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.viewsets import ViewSet

from .models import Ip21TagConfig
from .serializers import Ip21TagConfigSerializer


class TagsIp21ViewSet(ViewSet):
    """
    Gestion de la configuration des tags IP21 pour chaque champ de chaque feuille.

    GET  /api/tags-ip21/         → liste toutes les configs enregistrées
    POST /api/tags-ip21/bulk-update/ → upsert en masse (liste de {feuille_id, field_key, source, ip21_tag})
    """

    def list(self, request):
        """Retourne toutes les configs tags IP21 enregistrées en base."""
        qs = Ip21TagConfig.objects.all()
        serializer = Ip21TagConfigSerializer(qs, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['post'], url_path='bulk-update')
    def bulk_update(self, request):
        """
        Upsert en masse d'une liste de configurations.
        Body: [ { "feuille_id": "...", "field_key": "...", "source": "...", "ip21_tag": "..." }, ... ]
        """
        items = request.data
        if not isinstance(items, list):
            return Response(
                {'error': 'Le corps de la requête doit être une liste.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        errors = []
        upserted = []

        for i, item in enumerate(items):
            # Récupérer l'instance existante pour que UniqueTogetherValidator
            # l'exclue du contrôle d'unicité (comportement update, pas create)
            existing = Ip21TagConfig.objects.filter(
                feuille_id=item.get('feuille_id', ''),
                field_key=item.get('field_key', ''),
            ).first()
            serializer = (
                Ip21TagConfigSerializer(existing, data=item)
                if existing else
                Ip21TagConfigSerializer(data=item)
            )
            if not serializer.is_valid():
                errors.append({'index': i, 'errors': serializer.errors})
                continue

            obj = serializer.save()
            upserted.append(Ip21TagConfigSerializer(obj).data)

        if errors:
            return Response(
                {'errors': errors, 'upserted': upserted},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(upserted, status=status.HTTP_200_OK)

    @action(detail=False, methods=['post'], url_path='test-tag')
    def test_tag(self, request):
        """
        Teste la connexion à un tag IP21 et retourne un message compréhensible par tous.
        Body: { "tag": "30LI008" }
        Retourne: { "ok": bool, "message": str, "value": float|null, "unit": str|null }
        """
        tag = (request.data.get('tag') or '').strip()
        if not tag:
            return Response(
                {'ok': False, 'message': 'Veuillez saisir un identifiant de tag.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            from ip21_connector import get_current_value
        except ImportError:
            return Response({
                'ok': False,
                'message': "Le connecteur IP21 n'est pas disponible sur ce serveur.",
            })

        try:
            result = get_current_value(tag)
        except Exception as exc:
            return Response({
                'ok': False,
                'message': (
                    f"Impossible de joindre le serveur IP21. "
                    f"Vérifiez que le réseau est accessible. "
                    f"(Détail : {exc})"
                ),
            })

        if result is None:
            return Response({
                'ok': False,
                'message': (
                    f"Le tag « {tag} » est introuvable dans IP21. "
                    f"Vérifiez l'orthographe exacte (majuscules, points)."
                ),
            })

        value = result.get('value')
        unit = result.get('unit') or ''
        description = result.get('description') or ''

        if value is None:
            message = f"Tag « {tag} » trouvé, mais sa valeur actuelle est indisponible."
        else:
            message = f"Valeur actuelle : {value}"
            if unit:
                message += f" {unit}"
            if description:
                message += f"  —  {description}"

        return Response({
            'ok': True,
            'message': message,
            'value': value,
            'unit': unit or None,
            'description': description or None,
        })
