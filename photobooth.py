import qrcode
import subprocess
import socket
import cv2
import time
import os
import sys
import numpy as np
from PIL import Image, ImageOps

# ================= MODE ================= #
MODE = sys.argv[1] if len(sys.argv) > 1 else "1"
STYLE = sys.argv[2] if len(sys.argv) > 2 else "mono"

if MODE == "1":
    TOTAL_PHOTOS = 2
    FRAME_PATH = "frame1.png"
else:
    TOTAL_PHOTOS = 6
    FRAME_PATH = "frame2.png"

# ================= CONFIG ================= #
CAMERA_INDEX = 1
SAVE_FOLDER = "Booth_Photos"
COUNTDOWN_SECONDS = 5
QR_LIFETIME = 60  # secondss
PRINTER_NAME = "Brother_DCP_T820DW"

PRINT_WIDTH_IN = 4
PRINT_HEIGHT_IN = 6
PRINT_DPI = 300
# ======================================== #

os.makedirs(SAVE_FOLDER, exist_ok=True)

# ---------- UTIL ---------- #
def get_local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.connect(("8.8.8.8", 80))
    ip = s.getsockname()[0]
    s.close()
    return ip

def center_text(canvas, text, scale, thickness, y):
    h, w, _ = canvas.shape
    (tw, th), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, scale, thickness)
    x = (w - tw) // 2
    cv2.putText(
        canvas, text, (x, y),
        cv2.FONT_HERSHEY_SIMPLEX,
        scale, (255, 255, 255),
        thickness, cv2.LINE_AA
    )

# ---------- FRAME ---------- #
def detect_photo_slots(frame_path):
    frame = Image.open(frame_path).convert("RGBA")
    alpha = np.array(frame)[:, :, 3]
    mask = (alpha == 0).astype(np.uint8) * 255
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    slots = []
    h, w = alpha.shape
    for c in contours:
        x, y, cw, ch = cv2.boundingRect(c)
        if cw * ch > (w * h * 0.05):
            slots.append((x, y, cw, ch))
    return sorted(slots, key=lambda s: s[1])

def apply_frame(images):
    frame = Image.open(FRAME_PATH).convert("RGBA")
    slots = detect_photo_slots(FRAME_PATH)
    bg = Image.new("RGBA", frame.size, (0, 0, 0, 255))
    for img, (x, y, w, h) in zip(images, slots):
        bg.paste(ImageOps.fit(img, (w, h)), (x, y))
    return Image.alpha_composite(bg, frame).convert("RGB")

# ================= MAIN ================= #
def start_booth():
    print("PHOTOBOOTH STARTED", flush=True)

    cap = cv2.VideoCapture(CAMERA_INDEX)
    if not cap.isOpened():
        print("Camera not found")
        return

    WIN = "PHOTOBOOTH"
    cv2.namedWindow(WIN, cv2.WINDOW_NORMAL)
    cv2.setWindowProperty(WIN, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)
    cv2.waitKey(100)

    ret, frame = cap.read()
    SCREEN_H, SCREEN_W = frame.shape[:2]
    CENTER_Y = SCREEN_H // 2

    captured = []

    # ---------- CAPTURE ---------- #
    for _ in range(TOTAL_PHOTOS):
        for count in range(COUNTDOWN_SECONDS, 0, -1):
            start = time.time()
            while time.time() - start < 1:
                ret, frame = cap.read()
                if not ret:
                    continue

                frame = cv2.flip(frame, 1)
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                canvas = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)

                (tw, th), _ = cv2.getTextSize(
                    str(count),
                    cv2.FONT_HERSHEY_SIMPLEX, 8, 15
                )
                x = (SCREEN_W - tw) // 2
                y = CENTER_Y + th // 2

                cv2.putText(
                    canvas, str(count),
                    (x, y),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    8, (255, 255, 255), 15
                )

                cv2.imshow(WIN, canvas)
                cv2.waitKey(1)

        ret, frame = cap.read()
        if not ret:
            continue

        frame = cv2.flip(frame, 1)
        captured.append(Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)))

        # FLASH
        flash = np.ones((SCREEN_H, SCREEN_W, 3), dtype=np.uint8) * 255
        cv2.imshow(WIN, flash)
        cv2.waitKey(80)

    cap.release()

    # ---------- STRIP ---------- #
    final = apply_frame(captured)
    if STYLE == "mono":
        final = ImageOps.grayscale(final)

    w = int(PRINT_WIDTH_IN * PRINT_DPI)
    h = int(PRINT_HEIGHT_IN * PRINT_DPI)
    final = final.resize((w, h), Image.LANCZOS)

    filename = f"{SAVE_FOLDER}/Strip_{int(time.time())}.jpg"
    final.save(filename, dpi=(PRINT_DPI, PRINT_DPI))
    print("Printing 4x6 photo...", flush=True)

    os.system(
    f"lp -d Brother_DCP_T820DW "
    f"-o PageSize=4x6 "
    f"-o MediaType=photographic-glossy "
    f"-o InputSlot=by-pass-tray "
    f"-o ColorModel=RGB "
    f"-o cupsPrintQuality=High "
    f"-o scaling=100 "
    f"-o orientation-requested=3 "
    f"'{filename}'"
)


    # ---------- QR ---------- #
    PUBLIC_URL = "https://int-cars-checking-seal.trycloudflare.com"
    qr = qrcode.make(PUBLIC_URL)

    qr_path = "qr.png"
    qr.save(qr_path)

    subprocess.Popen(["python3", "qr_server.py", filename, str(QR_LIFETIME)])

    qr_img = cv2.imread(qr_path)
    qr_img = cv2.resize(qr_img, (260, 260))

    strip_preview = cv2.imread(filename)
    strip_preview = cv2.resize(strip_preview, (260, 390))

    # RE-FORCE FULLSCREEN
    cv2.namedWindow(WIN, cv2.WINDOW_NORMAL)
    cv2.setWindowProperty(WIN, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)
    cv2.waitKey(100)

    start = time.time()
    while time.time() - start < QR_LIFETIME:
        remaining = QR_LIFETIME - int(time.time() - start)
        canvas = np.zeros((SCREEN_H, SCREEN_W, 3), dtype=np.uint8)

        # LEFT: QR
        qy1 = CENTER_Y - 130
        canvas[qy1:qy1+260, 120:380] = qr_img

        # RIGHT: STRIP
        sy1 = CENTER_Y - 195
        canvas[sy1:sy1+390, SCREEN_W-380:SCREEN_W-120] = strip_preview

        # CENTER TEXT
        center_text(canvas, "YOUR STRIP IS READY", 1.6, 4, CENTER_Y - 160)
        center_text(canvas, "SCAN TO DOWNLOAD", 1.1, 3, CENTER_Y + 20)
        center_text(canvas, f"Available for {remaining} seconds", 0.9, 2, CENTER_Y + 60)

        cv2.imshow(WIN, canvas)
        cv2.waitKey(1)

    cv2.destroyAllWindows()
    os.remove(qr_path)

if __name__ == "__main__":
    start_booth()
