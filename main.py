from flask import Flask, request, jsonify
import urllib.request
import urllib.parse
import json
import re

app = Flask(__name__)

TARGET_URL = "https://sin-osint.wasmer.app/api/ai/chat"
DEFAULT_USER_ID = "b6d7c2b18012e1e707fe25593d792be754258d8254f90e9f"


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


# ============ Routes ============
@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "name": "SIN OSINT API",
        "status": "running",
        "endpoints": {
            "GET /lookup?phone=+201XXXXXXXXX": "استعلام عبر GET",
            "POST /lookup": "استعلام عبر JSON body"
        }
    })


@app.route("/lookup", methods=["GET"])
def lookup_get():
    phone = request.args.get("phone")
    user_id = request.args.get("user_id")

    if not phone:
        return jsonify({"error": "يجب تمرير ?phone=+"}), 400

    result = call_osint(phone, user_id)
    code = result.get("code", 200) if "error" in result else 200
    return jsonify({"success": "error" not in result, "phone": phone, **result}), code


@app.route("/lookup", methods=["POST"])
def lookup_post():
    body = request.get_json(silent=True) or {}
    phone = body.get("phone")
    user_id = body.get("user_id")

    if not phone:
        return jsonify({"error": "الحقل 'phone' مطلوب"}), 400

    result = call_osint(phone, user_id)
    code = result.get("code", 200) if "error" in result else 200
    return jsonify({"success": "error" not in result, "phone": phone, **result}), code


# ============ تشغيل محلي ============
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000, debug=True)