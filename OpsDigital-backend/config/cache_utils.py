"""
Utilitaire de cache pour les endpoints by-date-range.
TTL court pour réduire la charge DB sur les plages lourdes (mois, année).
"""
from django.conf import settings
from django.core.cache import cache


def get_or_set_by_date_range_cache(namespace, start, end, builder_fn, ttl=None):
    """
    Retourne le résultat en cache pour la plage (start, end) ou le calcule puis le met en cache.

    :param namespace: identifiant de l'API (ex. "analyses", "production").
    :param start: date début YYYY-MM-DD.
    :param end: date fin YYYY-MM-DD.
    :param builder_fn: callable sans argument qui retourne le dict { "YYYY-MM-DD": [ ... ], ... }.
    :param ttl: durée de vie en secondes (défaut: BY_DATE_RANGE_CACHE_TTL des settings).
    :return: dict prêt à être renvoyé en Response(data).
    """
    if ttl is None:
        ttl = getattr(settings, 'BY_DATE_RANGE_CACHE_TTL', 120)
    key = f"by_date_range:{namespace}:{start}:{end}"
    data = cache.get(key)
    if data is not None:
        return data
    data = builder_fn()
    cache.set(key, data, timeout=ttl)
    return data
