"""Optional cross-platform Desktop shell for the existing local-first Web app.

Install the optional Desktop requirements before launching:
    pip install -r desktop/requirements.txt
    python -m desktop.launcher

The analysis API and UI remain the same application; pywebview hosts the local
interface in a native window. No cloud upload is introduced by this launcher.
"""
from __future__ import annotations
import threading
import time


def main() -> None:
    try:
        import uvicorn
        import webview
    except ImportError as exc:
        raise SystemExit(
            "Desktop dependencies are optional. Install them with: "
            "pip install -r desktop/requirements.txt"
        ) from exc

    from core.config import APP_NAME
    from backend.main import app

    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=8765, log_level="warning"))
    server_thread = threading.Thread(target=server.run, daemon=True)
    server_thread.start()

    deadline = time.time() + 20
    while not server.started and server_thread.is_alive() and time.time() < deadline:
        time.sleep(0.1)
    if not server.started:
        server.should_exit = True
        raise RuntimeError("TNMAA local service did not start within 20 seconds")

    try:
        webview.create_window(APP_NAME, "http://127.0.0.1:8765", min_size=(1024, 700))
        webview.start()
    finally:
        server.should_exit = True
        server_thread.join(timeout=5)


if __name__ == "__main__":
    main()
