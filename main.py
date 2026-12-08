import http.server
import socketserver
import json
import urllib.request
import urllib.parse
import re
from datetime import datetime

# ============ الإعدادات ============
PORT = 8000
TARGET_URL = "https://sin-osint.wasmer.app/api/ai/chat"
DEFAULT_USER_ID = "b6d7c2b18012e1e707fe25593d792be754258d8254f90e9f"


# ============ استدعاء الخدمة ============
def call_osint(phone: str, user_id: str = None) -> dict:
    if not re.match(r"^\+?\d{7,15}$", phone.replace(" ", "")):
        return {"error": "رقم الهاتف غير صالح", "code": 400}

    headers = {
        "accept": "*/*",
        "accept-language": "ar-EG,ar;q=0.9,en-US;q=0.8,en;q=0.7",
        "content-type": "application/json",
        "cookie": f"sin_user_id={user_id or DEFAULT_USER_ID}",
        "origin": "https://sin-osint.wasmer.app",
        "referer": "https://sin-osint.wasmer.app/",
        "user-agent": (
            "Mozilla/5.0 (Linux; Android 10; K) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/137.0.0.0 Mobile Safari/537.36"
        ),
    }

    data = json.dumps({"message": phone}).encode("utf-8")
    req = urllib.request.Request(TARGET_URL, data=data, headers=headers, method="POST")

    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = resp.read().decode("utf-8", errors="replace")
            try:
                return {"success": True, "data": json.loads(body)}
            except json.JSONDecodeError:
                return {"success": True, "data": {"raw": body}}
    except urllib.error.HTTPError as e:
        return {"error": f"HTTP {e.code}", "detail": e.read().decode("utf-8", errors="replace"), "code": e.code}
    except urllib.error.URLError as e:
        return {"error": f"فشل الاتصال: {e.reason}", "code": 502}
    except Exception as e:
        return {"error": str(e), "code": 500}


# ============ HTTP Handler ============
class Handler(http.server.BaseHTTPRequestHandler):

    def _send(self, code: int, payload: dict):
        body = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        query = urllib.parse.parse_qs(parsed.query)

        # الصفحة الرئيسية
        if path == "/":
            self._send(200, {
                "name": "SIN OSINT API",
                "status": "running",
                "time": datetime.now().isoformat(),
                "endpoints": {
                    "GET /lookup?phone=+201067155420": "استعلام عبر GET",
                    "POST /lookup": "استعلام عبر JSON body"
                }
            })
            return

        # الاستعلام عبر GET
        if path == "/lookup":
            phone = query.get("phone", [None])[0]
            user_id = query.get("user_id", [None])[0]

            if not phone:
                self._send(400, {"error": "يجب تمرير ?phone=+"})
                return

            result = call_osint(phone, user_id)
            code = result.get("code", 200) if "error" in result else 200
            self._send(code, {
                "success": "error" not in result,
                "phone": phone,
                **result
            })
            return

        self._send(404, {"error": "المسار غير موجود"})

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)

        if parsed.path != "/lookup":
            self._send(404, {"error": "المسار غير موجود"})
            return

        try:
            length = int(self.headers.get("Content-Length", 0))
            raw = self.rfile.read(length).decode("utf-8") if length else "{}"
            body = json.loads(raw)
        except Exception as e:
            self._send(400, {"error": f"JSON غير صالح: {e}"})
            return

        phone = body.get("phone")
        user_id = body.get("user_id")

        if not phone:
            self._send(400, {"error": "الحقل 'phone' مطلوب"})
            return

        result = call_osint(phone, user_id)
        code = result.get("code", 200) if "error" in result else 200
        self._send(code, {
            "success": "error" not in result,
            "phone": phone,
            **result
        })

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def log_message(self, fmt, *args):
        print(f"[{datetime.now().strftime('%H:%M:%S')}] {self.address_string()} - {fmt % args}")


# ============ التشغيل ============
if __name__ == "__main__":
    with socketserver.ThreadingTCPServer(("0.0.0.0", PORT), Handler) as httpd:
        httpd.allow_reuse_address = True
        print(f"✅ السيرفر يعمل على: http://localhost:{PORT}")
        print(f"📌 مثال: http://localhost:{PORT}/lookup?phone=%2B20111111111")
        print("⛔ للإيقاف: Ctrl+C")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\n👋 تم الإيقاف")