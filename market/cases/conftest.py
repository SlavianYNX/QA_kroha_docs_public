"""SMTP-мока для тестов восстановления пароля (AUTH06)."""
from __future__ import annotations

import re
import socket
import socketserver
import threading
from email.message import EmailMessage
from email.parser import BytesParser

import pytest

# ---------------------------------------------------------------------------
# Sync SMTP-сервер (без asyncio, через socketserver)
# ---------------------------------------------------------------------------


class _SmtpHandler(socketserver.StreamRequestHandler):
    """Минимальный SMTP-сервер, ловящий письма."""

    server_instance: "_MailCapture" = None  # type: ignore

    def handle(self) -> None:
        self.wfile.write(b"220 mail.test ESMTP\r\n")

        while True:
            data = self.rfile.readline(4096)
            if not data:
                break
            line = data.decode("utf-8", errors="replace").strip()
            if not line:
                continue

            parts = line.split(None, 1)
            verb = parts[0].upper()
            arg = parts[1] if len(parts) > 1 else ""

            if verb in ("EHLO", "HELO"):
                self.wfile.write(b"250 mail.test\r\n")
            elif verb == "MAIL":
                self.wfile.write(b"250 OK\r\n")
            elif verb == "RCPT":
                self.wfile.write(b"250 OK\r\n")
            elif verb == "DATA":
                self.wfile.write(
                    b"354 End data with <CR><LF>.<CR><LF>\r\n"
                )
                # Читаем тело письма
                lines = []
                while True:
                    d = self.rfile.readline(4096)
                    if not d:
                        break
                    lines.append(d)
                    if d.strip() == b".":
                        break
                raw = b"".join(lines)
                # Парсим письмо
                parser = BytesParser()
                msg = parser.parsebytes(raw)
                self.server_instance.messages.append(msg)
                self.wfile.write(b"250 OK: queued\r\n")
            elif verb == "QUIT":
                self.wfile.write(b"221 Bye\r\n")
                break
            elif verb == "RSET":
                self.wfile.write(b"250 Reset OK\r\n")
            else:
                self.wfile.write(b"502 Not implemented\r\n")

        try:
            self.wfile.flush()
        except Exception:
            pass


class _SmtpServer(socketserver.TCPServer):
    allow_reuse_address = True
    daemon_threads = True


class _MailCapture:
    """SMTP-сервер для перехвата писем."""

    def __init__(self, port: int = 1025):
        self.port = port
        self.messages: list = []
        self._server: _SmtpServer | None = None
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        _SmtpHandler.server_instance = self
        self._server = _SmtpServer(("127.0.0.1", self.port), _SmtpHandler)
        self._thread = threading.Thread(
            target=self._server.serve_forever, daemon=True
        )
        self._thread.start()

    def stop(self) -> None:
        if self._server:
            self._server.shutdown()
            self._server.server_close()
        if self._thread:
            self._thread.join(timeout=3)

    def clear(self) -> None:
        self.messages.clear()

    def get_latest(self) -> EmailMessage | None:
        return self.messages[-1] if self.messages else None


_mail_capture: _MailCapture | None = None


@pytest.fixture(scope="session")
def smtp_capture():
    """Сессия: локальный SMTP-сервер на порту 1025."""
    global _mail_capture
    _mail_capture = _MailCapture(port=1025)
    _mail_capture.start()

    # Ждём пока сервер поднимется
    import time

    for _ in range(20):
        try:
            sock = socket.socket()
            sock.settimeout(0.5)
            sock.connect(("127.0.0.1", 1025))
            sock.close()
            break
        except Exception:
            time.sleep(0.25)

    yield _mail_capture

    if _mail_capture:
        _mail_capture.stop()


def get_reset_link(msg: EmailMessage) -> str | None:
    """Извлечь ссылку для сброса пароля из тела письма."""
    body = ""
    if msg.get_content_type() == "text/html":
        body = msg.get_payload(decode=True).decode("utf-8", errors="replace")
    elif msg.get_content_type() == "text/plain":
        body = msg.get_payload(decode=True).decode("utf-8", errors="replace")
    else:
        if msg.is_multipart():
            for part in msg.walk():
                ct = part.get_content_type()
                if ct == "text/plain":
                    body = part.get_payload(decode=True).decode(
                        "utf-8", errors="replace"
                    )
                    break
                elif ct == "text/html":
                    body = part.get_payload(decode=True).decode(
                        "utf-8", errors="replace"
                    )

    # Ищем ссылку с reset/forgot/token
    links = re.findall(
        r"(https?://[^\s\"'>]+(?:reset\.php|forgot[^\s\"']*token[^\s\"']*|auth=reset[^\s\"']*))",
        body,
    )
    return links[0] if links else None
