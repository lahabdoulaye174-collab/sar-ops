import hashlib
import random

from django.conf import settings
from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone


ROLE_CHOICES = [
    ('admin', 'Administrateur'),
    ('simple_user', 'Simple utilisateur'),
]


class Profile(models.Model):
    """Profil étendu lié au User Django."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='profile',
    )
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='simple_user')
    must_change_password = models.BooleanField(default=False)

    class Meta:
        verbose_name = 'Profil'
        verbose_name_plural = 'Profils'

    def __str__(self):
        return f"Profil de {self.user.email}"



class PasswordResetOTP(models.Model):
    """OTP à usage unique pour la réinitialisation de mot de passe."""

    OTP_EXPIRY_MINUTES = 10
    MAX_ATTEMPTS = 5

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='password_reset_otps',
    )
    otp_hash = models.CharField(max_length=64)   # SHA-256 hex du code à 6 chiffres
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    attempts = models.PositiveSmallIntegerField(default=0)
    used = models.BooleanField(default=False)

    class Meta:
        verbose_name = 'OTP réinitialisation mot de passe'

    @classmethod
    def generate_for_user(cls, user) -> str:
        """Supprime les anciens OTPs, crée un nouveau, retourne le code en clair."""
        cls.objects.filter(user=user).delete()
        code = f"{random.randint(100000, 999999)}"
        otp_hash = hashlib.sha256(code.encode()).hexdigest()
        cls.objects.create(
            user=user,
            otp_hash=otp_hash,
            expires_at=timezone.now() + timezone.timedelta(minutes=cls.OTP_EXPIRY_MINUTES),
        )
        return code

    def is_expired(self) -> bool:
        return timezone.now() > self.expires_at

    def verify(self, code: str) -> bool:
        """Vérifie le code. Incrémente les tentatives, détruit l'OTP si dépassement."""
        if self.used or self.is_expired():
            return False
        self.attempts += 1
        self.save(update_fields=['attempts'])
        if self.attempts > self.MAX_ATTEMPTS:
            self.delete()
            return False
        return hashlib.sha256(code.encode()).hexdigest() == self.otp_hash


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def create_user_profile(sender, instance, created, **kwargs):
    """Crée automatiquement un Profile pour tout nouvel utilisateur."""
    if created:
        Profile.objects.get_or_create(user=instance)
