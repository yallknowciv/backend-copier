import os
import requests
from flask import Flask, jsonify, request, Response, send_file

app = Flask(__name__)

with open("links.json", "r") as f:
    MIRRORS = json.load(f)
    
DATA_DIR = "mirror_data"
os.makedirs(DATA_DIR, exist_ok=True)

def endpoint_to_file(mirror_name, ep):
    ep = ep.strip("/")
    base_dir = os.path.join(DATA_DIR, mirror_name)
    if not ep:
        return os.path.join(base_dir, "index.dat")
    file_path = os.path.join(base_dir, ep)
    if ep.endswith("/"):
        file_path = os.path.join(file_path, "index.dat")
    else:
        file_path += ".dat" if not file_path.endswith(".dat") else ""
    os.makedirs(os.path.dirname(file_path), exist_ok=True)
    return file_path

@app.route("/", methods=["GET"])
def index():
    return "Made By Blankzz"

@app.route("/<mirror_name>/", defaults={"path": ""}, methods=["GET", "POST", "PUT", "DELETE"])
@app.route("/<mirror_name>/<path:path>", methods=["GET", "POST", "PUT", "DELETE"])
def mirror(mirror_name, path):
    if mirror_name not in MIRRORS:
        return jsonify({"error": f"Mirror '{mirror_name}' not found"}), 404

    original_base = MIRRORS[mirror_name]
    file_path = endpoint_to_file(mirror_name, path)

    if os.path.exists(file_path):
        with open(file_path, "rb") as f:
            content = f.read()
        type_path = file_path + ".type"
        if os.path.exists(type_path):
            with open(type_path, "r") as t:
                mimetype = t.read()
        else:
            mimetype = guess_mimetype(file_path)
            return Response(content, mimetype=mimetype)

    url = f"{original_base}/{path.lstrip('/')}"
    try:
        if request.method == "GET":
            r = requests.get(url, params=request.args, timeout=10)
        else:
            r = requests.request(
                method=request.method,
                url=url,
                params=request.args,
                data=request.get_data(),
                headers={key: value for key, value in request.headers.items() if key.lower() != "host"},
                timeout=10
            )
        r.raise_for_status()

        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        with open(file_path, "wb") as f:
            f.write(r.content)
        with open(file_path + ".type", "w") as t:
            t.write(r.headers.get("Content-Type", guess_mimetype(file_path)))

        return Response(r.content, mimetype=r.headers.get("Content-Type", guess_mimetype(file_path)))
    except requests.exceptions.HTTPError as e:
        code = e.response.status_code if e.response else 500
        return jsonify({"error": str(e), "status_code": code}), code
    except Exception as e:
        return jsonify({"error": str(e)}), 500

def guess_mimetype(file_path):
    if file_path.endswith(".json"):
        return "application/json"
    elif file_path.endswith(".html") or file_path.endswith(".htm"):
        return "text/html"
    elif file_path.endswith(".js"):
        return "application/javascript"
    elif file_path.endswith(".css"):
        return "text/css"
    elif file_path.endswith(".png"):
        return "image/png"
    elif file_path.endswith(".jpg") or file_path.endswith(".jpeg"):
        return "image/jpeg"
    elif file_path.endswith(".gif"):
        return "image/gif"
    elif file_path.endswith(".svg"):
        return "image/svg+xml"
    else:
        return "application/octet-stream" 

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
