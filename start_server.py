from flask import Flask, request, send_file
import subprocess
import os
import threading

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

app = Flask(
    __name__,
    static_folder=os.path.join(SCRIPT_DIR, "static"),
    static_url_path=""
)

PHOTOBOOTH_SCRIPT = os.path.join(SCRIPT_DIR, "photobooth.py")
PYTHON_EXEC = os.path.join(SCRIPT_DIR, "venv", "bin", "python")

booth_running = False
booth_process = None

def watch_booth_process():
    global booth_running, booth_process
    booth_process.wait()
    booth_running = False
    booth_process = None
    print("Booth finished. Ready for next group.")

@app.route("/qr-image")
def qr_image():
    qr_path = os.path.join(SCRIPT_DIR, "qr.png")
    if os.path.exists(qr_path):
        return send_file(qr_path, mimetype="image/png")
    return ("", 404)

@app.route("/", methods=["GET", "POST"])
def index():
    global booth_running, booth_process

    if request.method == "POST":
        if booth_running:
            return ("BUSY", 409)

        data = request.get_json(silent=True) or {}
        mode = str(data.get("mode", "1"))
        style = data.get("style", "mono")

        booth_running = True
        print(f"START → MODE {mode}, STYLE {style}")

        booth_process = subprocess.Popen(
            [PYTHON_EXEC, PHOTOBOOTH_SCRIPT, mode, style],
            cwd=SCRIPT_DIR,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )

        threading.Thread(target=watch_booth_process, daemon=True).start()
        return "STARTED"

    # 🔥 SERVE STATIC FRONTEND (REACT-CONVERTED UI)
    return app.send_static_file("index.html")

@app.route("/status")
def status():
    if not os.path.exists("booth_status.json"):
        return {"status": "idle"}
    with open("booth_status.json") as f:
        return f.read()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
