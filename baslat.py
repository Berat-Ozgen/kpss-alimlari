"""Hesapsız yerel KPSS uygulaması. Yalnız bu bilgisayardan erişilir."""
import argparse
import shutil
import sys
import threading
import time
import traceback
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "scraper"))
import kpss_scraper as k  # noqa: E402

ARALIK = 20 * 60
DOSYALAR = {
    "text/html; charset=utf-8": ["index.html"],
    "text/css; charset=utf-8": ["style.css"],
    "text/javascript; charset=utf-8": ["app.js", "sw.js", "match.js", "taban.js"],
    "application/json": ["data.json", "taban/P3.json", "taban/P93.json", "taban/P94.json"],
    "application/rss+xml": ["feed.xml"],
    "application/manifest+json": ["manifest.webmanifest"],
    "image/svg+xml": ["icon.svg", "kampus.svg"],
    "image/png": ["icon-192.png", "icon-512.png"],
    "font/woff2": ["manrope.woff2"],
}
TUR = {yol: tur for tur, yollar in DOSYALAR.items() for yol in yollar}


def hazirla(klasor, adres):
    klasor.mkdir(parents=True, exist_ok=True)
    for ad, kaynak in (("DATA", "data.json"), ("FEED", "feed.xml"),
                       ("SEEN", "scraper/seen.json"), ("TAKIP", "scraper/takip.json")):
        hedef = klasor / Path(kaynak).name
        if not hedef.exists():
            shutil.copyfile(ROOT / kaynak, hedef)
        setattr(k, ad, hedef)
    k.OCR_DIR = klasor / "ocr"
    k.SITE = adres


class Uygulama(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.headers.get("Host") not in {f"{ad}:{self.server.server_port}" for ad in ("localhost", "127.0.0.1")}:
            self.send_error(403)
            return
        yol = urlsplit(self.path).path.removeprefix("/") or "index.html"
        if yol not in TUR:
            self.send_error(404)
            return
        dosya = {"data.json": k.DATA, "feed.xml": k.FEED}.get(yol, ROOT / yol)
        try:
            veri = dosya.read_bytes()
        except OSError:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", TUR[yol])
        self.send_header("Content-Length", str(len(veri)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(veri)

    def log_message(self, *args):
        pass


def tara():
    while True:
        bas = time.monotonic()
        try:
            k.main()
        except Exception:
            traceback.print_exc()
            print("Güncelleme tamamlanamadı. Son liste korunuyor.", flush=True)
        time.sleep(max(60, ARALIK - (time.monotonic() - bas)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tarayicisiz", action="store_true", help="Tarayıcıyı otomatik açma")
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", 8765), Uygulama) as sunucu:
        adres = f"http://127.0.0.1:{sunucu.server_port}/"
        hazirla(ROOT / ".yerel", adres)
        print(f"KPSS Alımları · {adres} · Durdurmak için Ctrl+C", flush=True)
        threading.Thread(target=tara, daemon=True).start()
        if not args.tarayicisiz:
            webbrowser.open(adres)
        try:
            sunucu.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
