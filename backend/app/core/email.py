"""SMTP email delivery interface for OTP verification emails."""

import logging
import smtplib
import ssl
from email.message import EmailMessage
from email.utils import formataddr
from typing import Protocol

from app.core.config import get_settings

logger = logging.getLogger(__name__)


class EmailDeliveryError(Exception):
    """Raised when an outbound email cannot be sent safely."""


class EmailSender(Protocol):
    """Protocol for transactional OTP email dispatch."""

    def send_otp_email(
        self,
        *,
        to_email: str,
        otp_code: str,
        purpose: str,
        expires_in_seconds: int,
    ) -> None:
        """Deliver a short-lived OTP code to the recipient email."""


class SmtpEmailSender:
    """Real SMTP email sender configured from application settings."""

    def send_otp_email(
        self,
        *,
        to_email: str,
        otp_code: str,
        purpose: str,
        expires_in_seconds: int,
    ) -> None:
        settings = get_settings()
        if not settings.smtp_host or not settings.smtp_from_email:
            raise EmailDeliveryError("SMTP server is not configured.")

        action_label = (
            "complete your signup"
            if purpose == "signup_email_otp"
            else "sign in to your account"
        )
        window_minutes = expires_in_seconds // 60
        window_text = (
            f"{window_minutes} minute{'s' if window_minutes != 1 else ''}"
            if expires_in_seconds % 60 == 0
            else f"{expires_in_seconds} seconds"
        )

        msg = EmailMessage()
        msg["Subject"] = "Athletic_360 Verification Code"
        msg["From"] = formataddr((settings.smtp_from_name, settings.smtp_from_email))
        msg["To"] = to_email
        msg.set_content(
            f"Use this one-time verification code to {action_label}:\n\n"
            f"{otp_code}\n\n"
            f"This code expires in {window_text} ({expires_in_seconds} seconds).\n"
            "If you did not request this code, you can ignore this email.\n"
        )

        tls_context = ssl.create_default_context()
        try:
            if settings.smtp_use_ssl:
                with smtplib.SMTP_SSL(
                    settings.smtp_host,
                    settings.smtp_port,
                    timeout=settings.smtp_timeout_seconds,
                    context=tls_context,
                ) as server:
                    if settings.smtp_username:
                        server.login(settings.smtp_username, settings.smtp_password)
                    server.send_message(msg)
            else:
                with smtplib.SMTP(
                    settings.smtp_host,
                    settings.smtp_port,
                    timeout=settings.smtp_timeout_seconds,
                ) as server:
                    if settings.smtp_use_tls:
                        server.starttls(context=tls_context)
                    if settings.smtp_username:
                        server.login(settings.smtp_username, settings.smtp_password)
                    server.send_message(msg)
        except (smtplib.SMTPException, OSError) as exc:
            logger.error(
                "SMTP OTP email delivery failed",
                extra={"extra_data": {"error_type": type(exc).__name__}},
            )
            raise EmailDeliveryError("Unable to send verification email.") from exc


def get_email_sender() -> EmailSender:
    """FastAPI dependency returning the configured OTP email sender."""
    return SmtpEmailSender()
