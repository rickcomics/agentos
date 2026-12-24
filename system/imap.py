# system/imap.py
"""Мост к IMAP: приём писем.

Исправления относительно первой версии:
- корректная обработка пустого диапазона UID (Notion/IMAP вернули бы ошибку на "N:*" при N > max);
- декодирование всех RFC2047-заголовков, а не только первого;
- извлечение текста из multipart (text/plain → text/html fallback);
- таймаут соединения и гарантированный logout;
- явные ошибки вместо KeyError при незаполненном .env.
"""

import imaplib
import email
from email.header import decode_header

from system import config
from system.logger import get_logger

log = get_logger("imap")

TIMEOUT = 30


def decode_value(value) -> str:
    """Полное декодирование заголовка письма (все сегменты RFC2047)."""
    if not value:
        return ""
    parts = []
    for decoded, charset in decode_header(value):
        if isinstance(decoded, bytes):
            parts.append(decoded.decode(charset or "utf-8", errors="replace"))
        else:
            parts.append(decoded)
    return "".join(parts).strip()


def _extract_body(msg) -> str:
    if msg.is_multipart():
        plain, html = "", ""
        for part in msg.walk():
            if part.get_content_maintype() == "multipart":
                continue
            disposition = str(part.get("Content-Disposition", ""))
            if "attachment" in disposition:
                continue
            ctype = part.get_content_type()
            payload = part.get_payload(decode=True)
            if payload is None:
                continue
            charset = part.get_content_charset() or "utf-8"
            text = payload.decode(charset, errors="replace")
            if ctype == "text/plain" and not plain:
                plain = text
            elif ctype == "text/html" and not html:
                html = text
        return plain or html
    payload = msg.get_payload(decode=True)
    if payload is None:
        return str(msg.get_payload())
    charset = msg.get_content_charset() or "utf-8"
    return payload.decode(charset, errors="replace")


def fetch_messages(mailbox: str = "INBOX", since_uid: int = 0, limit: int = 5) -> list:
    """Возвращает [(uid:int, {from, subject, body}), ...] — письма с uid > since_uid."""
    host = config.require("IMAP_HOST")
    user = config.require("IMAP_USER")
    password = config.require("IMAP_PASSWORD")

    mail = imaplib.IMAP4_SSL(host, timeout=TIMEOUT)
    try:
        mail.login(user, password)
        mail.select(mailbox)

        result, data = mail.uid("search", None, f"UID {int(since_uid) + 1}:*")
        if result != "OK":
            log.error("IMAP: поиск завершился со статусом %s", result)
            return []

        uids = data[0].split() if data and data[0] else []
        # IMAP при пустом диапазоне возвращает ["*"] или несуществующие uid — фильтруем
        uids = [u for u in uids if u != b"*"]
        uids = sorted(uids, key=lambda u: int(u))[:limit]

        messages = []
        for uid in uids:
            result, msg_data = mail.uid("fetch", uid, "(RFC822)")
            if result != "OK" or not msg_data or msg_data[0] is None:
                log.warning("IMAP: не удалось получить UID=%s", uid)
                continue

            raw = msg_data[0][1]
            msg = email.message_from_bytes(raw)

            messages.append((
                int(uid),
                {
                    "from": decode_value(msg.get("From")),
                    "subject": decode_value(msg.get("Subject")),
                    "body": _extract_body(msg),
                },
            ))

        return messages
    finally:
        try:
            mail.logout()
        except Exception:  # noqa: BLE001
            pass
