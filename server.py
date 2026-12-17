"""Serve the app on loopback, letting the OS pick a port if needed."""

import errno
import os
import socket

from django.core.wsgi import get_wsgi_application
from waitress import serve
from waitress.server import create_server


def bind_local(listener, port):
    try:
        listener.bind(("127.0.0.1", port))
    except OSError as exc:
        # Windows may reserve a port even if no application is listening on it.
        if exc.errno not in (errno.EACCES, errno.EADDRINUSE) and getattr(
            exc, "winerror", None
        ) not in (10013, 10048):
            raise
        print(f"Port {port} is unavailable. Selecting a free local port.", flush=True)
        listener.bind(("127.0.0.1", 0))


def main():
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "core.settings")
    application = get_wsgi_application()
    if os.getenv("DB_HOST"):
        # Compose maps a host port to this fixed port inside the container.
        serve(
            application,
            host="0.0.0.0",
            port=int(os.getenv("PORT") or 8740),
            url_scheme="https" if os.getenv("RENDER_EXTERNAL_HOSTNAME") else "http",
        )
        return
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
        bind_local(listener, int(os.getenv("STAYWELL_PORT", "8740")))
        # Give Waitress the bound socket so no other process can take this port.
        server = create_server(application, sockets=[listener])
        print(
            f"Open http://127.0.0.1:{server.effective_port}  (Ctrl+C to stop)",
            flush=True,
        )
        server.run()


if __name__ == "__main__":
    main()
