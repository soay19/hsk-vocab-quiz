import hashlib
import http.server
import os
import socketserver
import urllib.parse
import urllib.request

PORT = 8765
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CACHE_DIR = os.path.join(BASE_DIR, "audio_cache_zh_v2")
os.makedirs(CACHE_DIR, exist_ok=True)


def fetch_tts_mp3(text: str) -> bytes:
    key = hashlib.md5(text.encode("utf-8")).hexdigest()
    cache_path = os.path.join(CACHE_DIR, f"{key}.mp3")
    if os.path.exists(cache_path) and os.path.getsize(cache_path) > 200:
        with open(cache_path, "rb") as f:
            return f.read()

    q = urllib.parse.quote(text)
    # Use Google Translate Mandarin Chinese (zh-CN) TTS for accurate Putonghua pronunciation
    urls = [
        f"https://translate.googleapis.com/translate_tts?ie=UTF-8&tl=zh-CN&client=gtx&q={q}",
        f"https://translate.google.com/translate_tts?ie=UTF-8&tl=zh-CN&client=tw-ob&q={q}",
    ]
    last_err = None
    for url in urls:
        try:
            req = urllib.request.Request(
                url,
                headers={
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                    "Referer": "https://translate.google.com/",
                },
            )
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = resp.read()
                if resp.status == 200 and len(data) > 200:
                    with open(cache_path, "wb") as f:
                        f.write(data)
                    return data
        except Exception as e:
            last_err = e
    raise RuntimeError(f"TTS fetch failed: {last_err}")


class QuizHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=BASE_DIR, **kwargs)

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/api/tts":
            params = urllib.parse.parse_qs(parsed.query)
            text = (params.get("q") or [""])[0].strip()
            if not text:
                self.send_error(400, "Missing q parameter")
                return
            try:
                audio = fetch_tts_mp3(text)
                self.send_response(200)
                self.send_header("Content-Type", "audio/mpeg")
                self.send_header("Content-Length", str(len(audio)))
                self.send_header("Cache-Control", "public, max-age=86400")
                self.end_headers()
                self.wfile.write(audio)
            except Exception as e:
                self.send_error(502, str(e))
            return
        super().do_GET()

    def log_message(self, format, *args):
        pass


class ThreadingHTTPServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


if __name__ == "__main__":
    with ThreadingHTTPServer(("127.0.0.1", PORT), QuizHandler) as httpd:
        print(f"HSK Quiz Server (Google zh-CN TTS) running at http://localhost:{PORT}", flush=True)
        httpd.serve_forever()
