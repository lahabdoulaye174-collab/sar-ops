"""
test_mail.py — Script de test d'envoi d'email via le relais SMTP SAR.
Utilise la même configuration que l'OTP d'OpsDigital.

Usage :
    python test_mail.py
"""

import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

# ── Configuration SMTP (identique à l'OTP OpsDigital) ──────────────────────
SMTP_HOST = "sar-sn.mail.protection.outlook.com"
SMTP_PORT = 25
SMTP_FROM = "notification@sar.sn"

# ── Destinataire ────────────────────────────────────────────────────────────
TO_EMAIL = "Dior.Diene@sar.sn"

# ── Corps du message ────────────────────────────────────────────────────────
subject = "Test envoi — OpsDigital"

text_body = (
    "Bonjour,\n\n"
    "Ceci est un email de test envoyé depuis le script test_mail.py.\n"
    "Si vous recevez ce message, le relais SMTP SAR fonctionne correctement.\n\n"
    "— OpsDigital"
)

html_body = """\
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
            <p  style="margin:4px 0 0;color:#c7d2fe;font-size:13px;">Test de relais SMTP</p>
          </td>
        </tr>
        <tr>
          <td style="padding:32px;">
            <p style="margin:0 0 16px;color:#374151;font-size:15px;">Bonjour,</p>
            <p style="margin:0 0 24px;color:#374151;font-size:14px;">
              Ceci est un email de test envoyé depuis le script <strong>test_mail.py</strong>.
            </p>
            <p style="margin:0;color:#374151;font-size:14px;">
              Si vous recevez ce message, le relais SMTP SAR fonctionne correctement.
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

# ── Envoi ────────────────────────────────────────────────────────────────────
msg = MIMEMultipart("alternative")
msg["From"] = SMTP_FROM
msg["To"] = TO_EMAIL
msg["Subject"] = subject
msg.attach(MIMEText(text_body, "plain", "utf-8"))
msg.attach(MIMEText(html_body, "html", "utf-8"))

print(f"Connexion à {SMTP_HOST}:{SMTP_PORT} ...")
try:
    server = smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=15)
    server.starttls()
    server.send_message(msg)
    server.quit()
    print(f"Email envoyé avec succès à {TO_EMAIL}")
except Exception as e:
    print(f"Échec de l'envoi : {e}")
