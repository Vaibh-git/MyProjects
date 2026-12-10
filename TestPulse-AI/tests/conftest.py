from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

import pytest


class _QuietDemoHandler(SimpleHTTPRequestHandler):
    def do_GET(self) -> None:  # noqa: N802 - stdlib handler API
        if self.path == "/demo" or self.path.startswith("/demo/"):
            self.path = self.path.removeprefix("/demo") or "/"
        super().do_GET()

    def log_message(self, format: str, *args: object) -> None:
        pass


@pytest.fixture(scope="session")
def saas_demo_url() -> str:
    """Serve the fictional B2B onboarding app on an ephemeral local port."""
    demo_root = Path(__file__).resolve().parents[1] / "demo_app"
    handler = partial(_QuietDemoHandler, directory=str(demo_root))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)
