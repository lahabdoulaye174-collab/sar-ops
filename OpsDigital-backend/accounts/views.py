import logging
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from django.contrib.auth import get_user_model
from django.core import signing
from rest_framework import status
from rest_framework.permissions import AllowAny, BasePermission, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from .models import PasswordResetOTP, Profile

logger = logging.getLogger(__name__)

_SMTP_HOST = 'sar-sn.mail.protection.outlook.com'
_SMTP_PORT = 25
_SMTP_FROM = 'notification@sar.sn'
_OTP_SALT  = 'opsdigital-password-reset'
from .serializers import (
    AdminCreateUserSerializer,
    AdminUserListSerializer,
    ChangePasswordSerializer,
    RegisterSerializer,
    UserMeSerializer,
    UserMeUpdateSerializer,
    CustomTokenObtainSerializer,
)

User = get_user_model()


class IsAdmin(BasePermission):
    """Accès réservé aux utilisateurs ayant le rôle 'admin'."""

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        try:
            return request.user.profile.role == 'admin'
        except Profile.DoesNotExist:
            return False


def _user_payload(request, user):
    """Payload utilisateur pour les réponses (sans mot de passe)."""
    return UserMeSerializer(user, context={'request': request}).data


class AuthLoginView(APIView):
    """
    POST /api/auth/login/
    Body: { "email": "...", "password": "..." }
    Returns: { "access", "refresh", "user": { "id", "email", "fullName", "role", "mustChangePassword" } }
    """
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = CustomTokenObtainSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_401_UNAUTHORIZED)
        user = serializer.validated_data['user']
        refresh = RefreshToken.for_user(user)
        return Response({
            'access': str(refresh.access_token),
            'refresh': str(refresh),
            'user': _user_payload(request, user),
        })


class AuthRefreshView(APIView):
    """
    POST /api/auth/refresh/
    Body: { "refresh": "<refresh_token>" }
    Returns: { "access" }
    """
    permission_classes = [AllowAny]

    def post(self, request):
        refresh_str = request.data.get('refresh')
        if not refresh_str:
            return Response(
                {'detail': 'Le champ "refresh" est requis.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            refresh = RefreshToken(refresh_str)
            access = str(refresh.access_token)
            return Response({'access': access})
        except Exception:
            return Response(
                {'detail': 'Token de rafraîchissement invalide ou expiré.'},
                status=status.HTTP_401_UNAUTHORIZED,
            )


class AuthMeView(APIView):
    """
    GET  /api/auth/me/  → utilisateur connecté (Bearer token)
    PATCH /api/auth/me/ → mise à jour fullName, email
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(_user_payload(request, request.user))

    def patch(self, request):
        serializer = UserMeUpdateSerializer(
            request.user,
            data=request.data,
            partial=True,
        )
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        user = serializer.save()
        return Response(_user_payload(request, user))


class AuthRegisterView(APIView):
    """
    POST /api/auth/register/
    Réservé aux administrateurs.
    Body: { "email", "password", "fullName?" }
    Returns: { "access", "refresh", "user" }
    """
    permission_classes = [IsAuthenticated, IsAdmin]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        user = serializer.save()
        refresh = RefreshToken.for_user(user)
        return Response({
            'access': str(refresh.access_token),
            'refresh': str(refresh),
            'user': _user_payload(request, user),
        }, status=status.HTTP_201_CREATED)


class AuthChangePasswordView(APIView):
    """
    POST /api/auth/change-password/
    Body: { "new_password": "..." }
    Utilisateur connecté (Bearer token).
    Efface aussi le flag must_change_password.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        request.user.set_password(serializer.validated_data['new_password'])
        request.user.save()
        # Effacer l'obligation de changer le mot de passe
        try:
            profile = request.user.profile
            if profile.must_change_password:
                profile.must_change_password = False
                profile.save(update_fields=['must_change_password'])
        except Profile.DoesNotExist:
            pass
        return Response({'detail': 'Mot de passe modifié avec succès.'})


class AdminUsersView(APIView):
    """
    GET  /api/auth/admin/users/  → liste tous les utilisateurs
    POST /api/auth/admin/users/  → crée un utilisateur (mot de passe par défaut)
    Admin uniquement.
    """
    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request):
        users = User.objects.all().select_related('profile').order_by('email')
        return Response(AdminUserListSerializer(users, many=True).data)

    def post(self, request):
        serializer = AdminCreateUserSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        user = serializer.save()
        return Response(AdminUserListSerializer(user).data, status=status.HTTP_201_CREATED)



class AdminUserToggleActiveView(APIView):
    """
    PATCH /api/auth/admin/users/<user_id>/toggle-active/
    Active ou désactive un compte utilisateur.
    Admin uniquement.
    """
    permission_classes = [IsAuthenticated, IsAdmin]

    def patch(self, request, user_id):
        try:
            target = User.objects.get(pk=user_id)
        except User.DoesNotExist:
            return Response({'detail': 'Utilisateur introuvable.'}, status=status.HTTP_404_NOT_FOUND)
        if target == request.user:
            return Response({'detail': 'Vous ne pouvez pas désactiver votre propre compte.'}, status=status.HTTP_400_BAD_REQUEST)
        target.is_active = not target.is_active
        target.save(update_fields=['is_active'])
        return Response(AdminUserListSerializer(target).data)


def _send_otp_email(to_email: str, code: str, full_name: str) -> None:
    """Envoie l'OTP par email via le relais SMTP SAR (sans authentification)."""
    subject = "OpsDigital — Code de vérification"
    text_body = (
        f"Bonjour {full_name},\n\n"
        f"Votre code de réinitialisation de mot de passe OpsDigital est :\n\n"
        f"  {code}\n\n"
        f"Ce code est valable 10 minutes.\n"
        f"Si vous n'êtes pas à l'origine de cette demande, ignorez simplement cet e-mail.\n\n"
        f"— L'équipe OpsDigital"
    )
    html_body = f"""
<!DOCTYPE html>
<html lang="fr">
<body style="margin:0;padding:0;background:#f3f4f6;font-family:Arial,sans-serif;">
  <table width="100%" cellpadding="0" cellspacing="0" style="padding:40px 0;">
    <tr><td align="center">
      <table width="480" cellpadding="0" cellspacing="0"
             style="background:#fff;border-radius:10px;border:1px solid #e5e7eb;overflow:hidden;">
        <tr>
          <td style="background:#3c50e0;padding:24px 32px;">
            <h2 style="margin:0;color:#fff;font-size:20px;">OpsDigital</h2>
            <p  style="margin:4px 0 0;color:#c7d2fe;font-size:13px;">Réinitialisation de mot de passe</p>
          </td>
        </tr>
        <tr>
          <td style="padding:32px;">
            <p style="margin:0 0 16px;color:#374151;font-size:15px;">Bonjour <strong>{full_name}</strong>,</p>
            <p style="margin:0 0 24px;color:#374151;font-size:14px;">
              Voici votre code de vérification à 6 chiffres :
            </p>
            <div style="text-align:center;margin:0 0 28px;">
              <span style="display:inline-block;background:#eff2ff;border:2px solid #3c50e0;
                           border-radius:10px;padding:14px 36px;font-size:36px;font-weight:700;
                           letter-spacing:10px;color:#3c50e0;">{code}</span>
            </div>
            <p style="margin:0 0 8px;color:#6b7280;font-size:13px;">
              ⏱ Ce code expire dans <strong>10 minutes</strong>.
            </p>
            <p style="margin:0;color:#6b7280;font-size:13px;">
              Si vous n'êtes pas à l'origine de cette demande, ignorez cet e-mail.
            </p>
          </td>
        </tr>
        <tr>
          <td style="background:#f9fafb;padding:16px 32px;border-top:1px solid #e5e7eb;">
            <p style="margin:0;color:#9ca3af;font-size:11px;text-align:center;">
              © OpsDigital — Accès réservé au personnel SAR
            </p>
          </td>
        </tr>
      </table>
    </td></tr>
  </table>
</body>
</html>"""

    msg = MIMEMultipart('alternative')
    msg['From'] = _SMTP_FROM
    msg['To'] = to_email
    msg['Subject'] = subject
    msg.attach(MIMEText(text_body, 'plain', 'utf-8'))
    msg.attach(MIMEText(html_body, 'html', 'utf-8'))

    server = smtplib.SMTP(_SMTP_HOST, _SMTP_PORT, timeout=15)
    try:
        server.starttls()
        server.send_message(msg)
    finally:
        server.quit()


class ForgotPasswordView(APIView):
    """
    POST /api/auth/forgot-password/
    Body: { "email": "..." }
    Génère un OTP et l'envoie par email.
    Retourne toujours 200 (ne révèle pas si l'email existe).
    """
    permission_classes = [AllowAny]
    _GENERIC_MSG = "Si cet e-mail est enregistré, un code de vérification vous a été envoyé."

    def post(self, request):
        email = request.data.get('email', '').strip().lower()
        if not email:
            return Response({'detail': 'Le champ "email" est requis.'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            user = User.objects.get(email=email, is_active=True)
        except User.DoesNotExist:
            # Ne pas révéler si l'email existe ou non
            return Response({'detail': self._GENERIC_MSG})

        code = PasswordResetOTP.generate_for_user(user)
        full_name = user.first_name or email.split('@')[0]
        try:
            _send_otp_email(email, code, full_name)
            logger.info("OTP envoyé à %s", email)
        except Exception as exc:
            logger.error("Échec envoi OTP à %s : %s", email, exc)
            return Response(
                {'detail': 'Impossible d\'envoyer l\'e-mail. Contactez un administrateur.'},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        return Response({'detail': self._GENERIC_MSG})


class VerifyOTPView(APIView):
    """
    POST /api/auth/verify-otp/
    Body: { "email": "...", "otp": "123456" }
    Vérifie l'OTP et retourne un reset_token (valable 15 min).
    """
    permission_classes = [AllowAny]

    def post(self, request):
        email = request.data.get('email', '').strip().lower()
        otp_code = str(request.data.get('otp', '')).strip()

        try:
            user = User.objects.get(email=email, is_active=True)
        except User.DoesNotExist:
            return Response({'detail': 'Code invalide ou expiré.'}, status=status.HTTP_400_BAD_REQUEST)

        otp_obj = PasswordResetOTP.objects.filter(user=user, used=False).first()
        if not otp_obj or not otp_obj.verify(otp_code):
            return Response({'detail': 'Code invalide ou expiré.'}, status=status.HTTP_400_BAD_REQUEST)

        otp_obj.used = True
        otp_obj.save(update_fields=['used'])

        reset_token = signing.dumps({'uid': user.pk}, salt=_OTP_SALT)
        return Response({'reset_token': reset_token})


class ResetPasswordView(APIView):
    """
    POST /api/auth/reset-password/
    Body: { "reset_token": "...", "new_password": "..." }
    Réinitialise le mot de passe (reset_token valable 15 min).
    """
    permission_classes = [AllowAny]

    def post(self, request):
        reset_token = request.data.get('reset_token', '').strip()
        new_password = request.data.get('new_password', '')

        if len(new_password) < 8:
            return Response(
                {'detail': 'Le mot de passe doit contenir au moins 8 caractères.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            data = signing.loads(reset_token, salt=_OTP_SALT, max_age=900)  # 15 min
            user = User.objects.get(pk=data['uid'], is_active=True)
        except Exception:
            return Response({'detail': 'Lien expiré ou invalide.'}, status=status.HTTP_400_BAD_REQUEST)

        user.set_password(new_password)
        user.save()
        try:
            profile = user.profile
            if profile.must_change_password:
                profile.must_change_password = False
                profile.save(update_fields=['must_change_password'])
        except Profile.DoesNotExist:
            pass

        logger.info("Mot de passe réinitialisé pour %s", user.email)
        return Response({'detail': 'Mot de passe réinitialisé avec succès.'})


