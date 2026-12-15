"""Launch CashMind on the local computer and open the system browser."""
import threading
import time
import urllib.request
import webbrowser

import uvicorn


def open_app():
    for _ in range(40):
        try:
            with urllib.request.urlopen("http://127.0.0.1:8000/health", timeout=1) as response:
                if response.status == 200:
                    webbrowser.open("http://127.0.0.1:8000")
                    return
        except OSError:
            time.sleep(.5)


if __name__ == "__main__":
    threading.Thread(target=open_app, daemon=True).start()
    uvicorn.run("cashmind.api:app", host="127.0.0.1", port=8000)
