import os, time, json
from flask import Flask, jsonify, request
import requests

app = Flask(__name__)

HOSTS = [
    "jac.red", "jac-red.ru", "jacred.freebie.tom.ru",
    "jr.maxvol.pro", "jacred.su"
]
QUERY = "/api/v2.0/indexers/all/results?apikey=&Query=test"
TIMEOUT = 5
HEADERS = {"User-Agent": "Mozilla/5.0 (tracker-check)"}

@app.after_request
def add_cors(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    return response

def check_host(host):
    url = f"https://{host}{QUERY}"
    start = time.time()
    try:
        r = requests.get(url, timeout=TIMEOUT, headers=HEADERS)
        ms = round((time.time() - start) * 1000)
        ok = 200 <= r.status_code < 400
        parsed = None
        try:
            parsed = r.json()
        except (ValueError, json.JSONDecodeError):
            if ok:
                return {"name": host, "ok": False, "code": r.status_code,
                        "ms": ms, "error": "не JSON в ответе"}
        if ok and isinstance(parsed, list):
            return {"name": host, "ok": True, "code": r.status_code,
                    "ms": ms, "results": len(parsed), "error": None}
        if ok:
            return {"name": host, "ok": True, "code": r.status_code,
                    "ms": ms, "error": None}
        return {"name": host, "ok": False, "code": r.status_code,
                "ms": ms, "error": f"HTTP {r.status_code}"}
    except requests.exceptions.Timeout:
        return {"name": host, "ok": False, "code": None,
                "ms": round((time.time() - start) * 1000), "error": "таймаут"}
    except requests.exceptions.SSLError:
        return {"name": host, "ok": False, "code": None,
                "ms": round((time.time() - start) * 1000), "error": "ошибка SSL"}
    except Exception as e:
        return {"name": host, "ok": False, "code": None,
                "ms": round((time.time() - start) * 1000), "error": str(e)}

@app.route("/check")
def check():
    mirror = request.args.get("mirror")
    if mirror:
        targets = [h for h in HOSTS if h == mirror]
        if not targets:
            return jsonify({"checked_at": time.strftime("%Y-%m-%dT%H:%M:%SZ"),
                            "results": []})
        results = [check_host(targets[0])]
    else:
        results = [check_host(h) for h in HOSTS]
    return jsonify({
        "checked_at": time.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "results": results
    })

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
