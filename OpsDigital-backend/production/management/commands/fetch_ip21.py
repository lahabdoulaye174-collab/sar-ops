"""
Commande Django : récupère les valeurs IP21 courantes pour tous les modules
et les enregistre dans le créneau horaire correspondant à l'heure actuelle.

Usage :
    python manage.py fetch_ip21
    python manage.py fetch_ip21 --date 2026-03-17
"""
import datetime
import logging

from django.core.management.base import BaseCommand
from django.utils import timezone

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "Synchronise les valeurs IP21 pour tous les modules (créneau horaire actuel)"

    def add_arguments(self, parser):
        parser.add_argument(
            '--date',
            type=str,
            default=None,
            help="Date au format YYYY-MM-DD (défaut : aujourd'hui)",
        )

    def handle(self, *args, **options):
        date_str = options['date'] or timezone.localtime(timezone.now()).strftime('%Y-%m-%d')

        self.stdout.write(
            self.style.NOTICE(
                f"[fetch_ip21] Démarrage de la synchronisation IP21 pour le {date_str}"
            )
        )

        results = {}

        # ── Production ────────────────────────────────────────────────────
        try:
            from production.views import _sync_ip21_to_production
            _sync_ip21_to_production(date_str)
            results['production'] = 'OK'
        except Exception as exc:
            results['production'] = f'ERREUR : {exc}'
            logger.exception("fetch_ip21 — production")

        # ── ATM Merox Pre-Flash ───────────────────────────────────────────
        try:
            from atm_merox.views import _sync_ip21_to_atm_merox
            _sync_ip21_to_atm_merox(date_str)
            results['atm_merox'] = 'OK'
        except Exception as exc:
            results['atm_merox'] = f'ERREUR : {exc}'
            logger.exception("fetch_ip21 — atm_merox")

        # ── Compresseur K244 ──────────────────────────────────────────────
        try:
            from compresseur_k244.views import _sync_ip21_to_compresseur_k244
            _sync_ip21_to_compresseur_k244(date_str)
            results['compresseur_k244'] = 'OK'
        except Exception as exc:
            results['compresseur_k244'] = f'ERREUR : {exc}'
            logger.exception("fetch_ip21 — compresseur_k244")

        # ── Compresseur K245 ──────────────────────────────────────────────
        try:
            from compresseur_k245.views import _sync_ip21_to_compresseur_k245
            _sync_ip21_to_compresseur_k245(date_str)
            results['compresseur_k245'] = 'OK'
        except Exception as exc:
            results['compresseur_k245'] = f'ERREUR : {exc}'
            logger.exception("fetch_ip21 — compresseur_k245")

        # ── Réformateur catalytique ───────────────────────────────────────
        try:
            from reformateur.views import _sync_ip21_to_reformateur
            _sync_ip21_to_reformateur(date_str)
            results['reformateur'] = 'OK'
        except Exception as exc:
            results['reformateur'] = f'ERREUR : {exc}'
            logger.exception("fetch_ip21 — reformateur")

        # ── Gaz ──────────────────────────────────────────────────────────
        try:
            from gaz.views import _sync_ip21_to_gaz
            _sync_ip21_to_gaz(date_str)
            results['gaz'] = 'OK'
        except Exception as exc:
            results['gaz'] = f'ERREUR : {exc}'
            logger.exception("fetch_ip21 — gaz")

        # ── Mouvement des bacs ────────────────────────────────────────────
        try:
            from mouvement_des_bacs.views import _sync_ip21_to_mouvement_bacs
            _sync_ip21_to_mouvement_bacs(date_str)
            results['mouvement_des_bacs'] = 'OK'
        except Exception as exc:
            results['mouvement_des_bacs'] = f'ERREUR : {exc}'
            logger.exception("fetch_ip21 — mouvement_des_bacs")

        # ── Résumé ────────────────────────────────────────────────────────
        self.stdout.write("")
        self.stdout.write(self.style.NOTICE("-- Resultats ----------------------------------"))
        for module, status in results.items():
            if status == 'OK':
                self.stdout.write(self.style.SUCCESS(f"  {module:<25} {status}"))
            else:
                self.stdout.write(self.style.ERROR(f"  {module:<25} {status}"))

        self.stdout.write(
            self.style.SUCCESS(
                f"\n[fetch_ip21] Synchronisation terminée — {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
            )
        )
