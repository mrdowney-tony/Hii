"""Local launcher for Havells DigiTap Web App."""

from __future__ import annotations

import os
import threading
import time
import webbrowser

import uvicorn


def _open_browser(url: str) -> None:
    time.sleep(1.0)
    try:
        webbrowser.open(url)
    except Exception:
        pass


def main() -> None:
    host = os.environ.get("DIGITAP_HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "8000"))
    url = f"http://{host}:{port}"
    if not os.environ.get("DIGITAP_NO_BROWSER"):
        threading.Thread(target=_open_browser, args=(url,), daemon=True).start()
    uvicorn.run("web.server:app", host=host, port=port, log_level="info")


if __name__ == "__main__":
    main()
