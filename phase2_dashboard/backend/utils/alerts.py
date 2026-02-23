"""
Alert System — Email / SMS notifications for anomaly events.

Supports:
  - SMTP email alerts
  - (Future) Twilio SMS
  - (Future) Slack webhook
"""

import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime

from config import settings


async def send_email_alert(
    camera_id: str,
    anomaly_score: float,
    confidence: float,
    prediction: str,
    timestamp: datetime,
):
    """Send an email alert for an anomaly detection event."""
    if not settings.ALERT_EMAIL_ENABLED:
        return

    subject = f"[ALERT] Traffic Anomaly Detected — Camera {camera_id}"
    body = f"""
    ⚠️ Traffic Anomaly Alert
    ═══════════════════════════════
    Camera:      {camera_id}
    Prediction:  {prediction}
    Score:       {anomaly_score:.4f}
    Confidence:  {confidence:.1f}%
    Timestamp:   {timestamp.isoformat()}
    Model:       QNN v{settings.APP_VERSION}
    ═══════════════════════════════

    Please review the live dashboard for more details.
    """

    msg = MIMEMultipart()
    msg["From"] = settings.SMTP_USER
    msg["Subject"] = subject
    msg.attach(MIMEText(body, "plain"))

    try:
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as server:
            server.starttls()
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            for recipient in settings.ALERT_RECIPIENTS:
                msg["To"] = recipient
                server.send_message(msg)
        print(f"[Alert] Email sent for camera {camera_id}")
    except Exception as e:
        print(f"[Alert] Email failed: {e}")


def should_alert(anomaly_score: float, threshold: float = 0.7) -> bool:
    """Determine if an alert should be triggered based on anomaly score."""
    return anomaly_score >= threshold
