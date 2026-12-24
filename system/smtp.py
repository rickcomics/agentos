# system/smtp.py
"""Мост к SMTP: отправка писем. Поддержка SSL (465) и STARTTLS (587)."""

import smtplib
from email.mime.text import MIMEText
from email.utils import formataddr

from system import config
from system.logger import get_logger

log = get_logger("smtp")

TIMEOUT = 30


def send_email(to: str, subject: str, body: str, from_email: str = "") -> bool:
    """Отправляет письмо. Возвращает True при успехе, False при ошибке."""
    from_email = from_email or config.get("SMTP_FROM") or config.get("SMTP_USER")
    if not from_email:
        log.error("SMTP: не задан отправитель (from_email / SMTP_FROM)")
        return False

    msg = MIMEText(body, "plain", "utf-8")
    msg["Subject"] = subject
    msg["From"] = formataddr(("AgentOS", from_email))
    msg["To"] = to

    host = config.require("SMTP_HOST")
    port = int(config.get("SMTP_PORT", "465"))
    user = config.get("SMTP_USER")
    password = config.get("SMTP_PASSWORD")

    try:
        if port == 465:
            server = smtplib.SMTP_SSL(host, port, timeout=TIMEOUT)
        else:
            server = smtplib.SMTP(host, port, timeout=TIMEOUT)
            server.starttls()

        with server:
            if user and password:
                server.login(user, password)
            server.sendmail(from_email, [to], msg.as_string())

        log.info("Письмо отправлено → %s", to)
        return True
    except Exception as e:  # noqa: BLE001 — вызывающий агент решает, что делать
        log.error("SMTP: ошибка отправки → %s: %s", to, e)
        return False
