from flask import Flask, send_file
import threading
import time
import os
import sys

app = Flask(__name__)

IMAGE_PATH = sys.argv[1]
LIFETIME = int(sys.argv[2])  # seconds

@app.route("/")
def download():
    return send_file(IMAGE_PATH, as_attachment=True)

def shutdown():
    time.sleep(LIFETIME)
    if os.path.exists(IMAGE_PATH):
        os.remove(IMAGE_PATH)
    os._exit(0)

if __name__ == "__main__":
    threading.Thread(target=shutdown, daemon=True).start()
    app.run(host="0.0.0.0", port=9090)
