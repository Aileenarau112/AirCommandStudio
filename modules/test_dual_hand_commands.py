import argparse
import time
import warnings

import cv2
import joblib
import mediapipe as mp
import numpy as np
import pyautogui

from pathlib import Path
from gesture_commands import GestureCommandMapper, get_command
from presentation_controller import PresentationController

warnings.filterwarnings("ignore", message="X does not have valid feature names")


# ==========================================
# AIRCOMMAND STUDIO
# DUAL HAND PRESENTATION CONTROLLER
# LOW-LATENCY UPGRADED VERSION
# ==========================================


def parse_args():
    parser = argparse.ArgumentParser(
        description="AirCommand Studio - Dual Hand Presentation Controller"
    )
    parser.add_argument("--camera", type=int, default=0)
    parser.add_argument("--smoothing", type=float, default=0.78)
    parser.add_argument("--stable-frames", type=int, default=3)
    parser.add_argument("--margin", type=float, default=0.08)
    return parser.parse_args()


args = parse_args()

# ==========================================
# 1. KONFIGURASI
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent
MODEL_FOLDER = BASE_DIR / "models"

CAMERA_INDEX = args.camera
FRAME_WIDTH = 640
FRAME_HEIGHT = 480
CAMERA_FPS = 30

STABLE_FRAMES = max(1, args.stable_frames)
SMOOTHING_FACTOR = float(np.clip(args.smoothing, 0.2, 0.95))
POINTER_MARGIN = float(np.clip(args.margin, 0.0, 0.25))
MIN_POINTER_DISTANCE = 1
POINTING_RELEASE_FRAMES = 4

cv2.setUseOptimized(True)


# ==========================================
# 2. LOAD & WARM-UP MODEL KNN
# ==========================================

try:
    models = {
        "Left": joblib.load(MODEL_FOLDER / "knn_left.joblib"),
        "Right": joblib.load(MODEL_FOLDER / "knn_right.joblib")
    }

    # Warm-up sekali di awal agar frame pertama tidak lag
    dummy_input = np.zeros((1, 63), dtype=np.float32)
    for model in models.values():
        model.predict(dummy_input)

    print("[OK] Kedua model KNN berhasil dimuat & siap (fast mode)!")
except Exception as error:
    print("[ERROR] Gagal memuat model:", error)
    raise SystemExit


# ==========================================
# 3. COMMAND CONTROLLER
# ==========================================

command_mapper = GestureCommandMapper(stable_frames=STABLE_FRAMES)
controller = PresentationController()

pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0

print("[OK] Gesture Mapper berhasil dimuat!")
print("[OK] Presentation Controller berhasil dimuat!")


# ==========================================
# 4. MEDIAPIPE
# ==========================================

mp_hands = mp.solutions.hands
mp_drawing = mp.solutions.drawing_utils


# ==========================================
# 5. EKSTRAKSI FITUR (NUMPY FAST)
# ==========================================

def extract_features(hand_landmarks):
    landmarks = hand_landmarks.landmark
    wrist = landmarks[0]

    coords = np.array(
        [
            [point.x - wrist.x, point.y - wrist.y, point.z - wrist.z]
            for point in landmarks
        ],
        dtype=np.float32
    )

    scale = max(float(np.max(np.abs(coords))), 1e-6)
    return (coords / scale).reshape(1, -1)


# ==========================================
# 6. PREDIKSI GESTUR KNN (TANPA DATAFRAME)
# ==========================================

def predict_gesture(model, features):
    return model.predict(features)[0]


# ==========================================
# 7. EKSEKUSI COMMAND
# ==========================================

def execute_gesture_command(side, event):
    print(f"\n[COMMAND] {side}: {event}")

    try:
        result = controller.execute(event)
        if result:
            print(f"[SUCCESS] Command executed: {event}")
    except pyautogui.FailSafeException:
        raise
    except Exception as error:
        print(f"[ERROR] Command gagal: {error}")


# ==========================================
# 8. POINTER CONFIGURATION
# ==========================================

screen_width, screen_height = pyautogui.size()

smooth_x = None
smooth_y = None
last_sent_x = None
last_sent_y = None
pointing_miss_count = 0


# ==========================================
# 9. POINTER MOVEMENT (LOW-LATENCY)
# ==========================================

def move_pointer(index_tip):
    global smooth_x, smooth_y, last_sent_x, last_sent_y

    target_x = int(
        np.interp(
            index_tip.x,
            [POINTER_MARGIN, 1.0 - POINTER_MARGIN],
            [0, screen_width - 1]
        )
    )
    target_y = int(
        np.interp(
            index_tip.y,
            [POINTER_MARGIN, 1.0 - POINTER_MARGIN],
            [0, screen_height - 1]
        )
    )

    if smooth_x is None:
        smooth_x = target_x
        smooth_y = target_y
    else:
        smooth_x = int(
            (1.0 - SMOOTHING_FACTOR) * smooth_x
            + SMOOTHING_FACTOR * target_x
        )
        smooth_y = int(
            (1.0 - SMOOTHING_FACTOR) * smooth_y
            + SMOOTHING_FACTOR * target_y
        )

    needs_pen_down = controller.annotation_enabled and not controller.mouse_pressed
    moved_enough = (
        last_sent_x is None
        or abs(smooth_x - last_sent_x) >= MIN_POINTER_DISTANCE
        or abs(smooth_y - last_sent_y) >= MIN_POINTER_DISTANCE
    )

    if needs_pen_down or moved_enough:
        controller.move_pointer(smooth_x, smooth_y)
        last_sent_x = smooth_x
        last_sent_y = smooth_y


# ==========================================
# 10. MEMBUKA WEBCAM
# ==========================================

camera = cv2.VideoCapture(CAMERA_INDEX, cv2.CAP_DSHOW)

if not camera.isOpened():
    camera.release()
    print("[INFO] Mencoba MSMF...")
    camera = cv2.VideoCapture(CAMERA_INDEX, cv2.CAP_MSMF)

if not camera.isOpened():
    print("[ERROR] Webcam tidak dapat dibuka!")
    camera.release()
    raise SystemExit

camera.set(cv2.CAP_PROP_FRAME_WIDTH, FRAME_WIDTH)
camera.set(cv2.CAP_PROP_FRAME_HEIGHT, FRAME_HEIGHT)
camera.set(cv2.CAP_PROP_FPS, CAMERA_FPS)
camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)

print("[OK] Webcam aktif!")
print(
    f"[INFO] Smoothing={SMOOTHING_FACTOR}, StableFrames={STABLE_FRAMES}, "
    "Tekan Q untuk keluar."
)


# ==========================================
# 11. REAL-TIME GESTURE RECOGNITION
# ==========================================

prev_time = time.perf_counter()
fps = 0.0

try:
    with mp_hands.Hands(
        static_image_mode=False,
        max_num_hands=2,
        model_complexity=0,
        min_detection_confidence=0.6,
        min_tracking_confidence=0.6
    ) as hands:

        while True:
            success, frame = camera.read()
            if not success:
                print("[ERROR] Gagal membaca webcam!")
                break

            frame = cv2.flip(frame, 1)
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            rgb_frame.flags.writeable = False
            results = hands.process(rgb_frame)

            predictions = {"Left": "NO HAND", "Right": "NO HAND"}
            detected_hands = {}

            # ==================================
            # 12. DETEKSI DUA TANGAN
            # ==================================

            if results.multi_hand_landmarks and results.multi_handedness:
                for hand_landmarks, handedness in zip(
                    results.multi_hand_landmarks,
                    results.multi_handedness
                ):
                    side = handedness.classification[0].label
                    if side not in models:
                        continue

                    detected_hands[side] = hand_landmarks

                    mp_drawing.draw_landmarks(
                        frame,
                        hand_landmarks,
                        mp_hands.HAND_CONNECTIONS
                    )

                    features = extract_features(hand_landmarks)
                    predictions[side] = predict_gesture(models[side], features)

            # ==================================
            # 13. EKSEKUSI COMMAND
            # ==================================

            for side in ("Left", "Right"):
                gesture = predictions[side]
                command = get_command(side, gesture)
                event = command_mapper.update(side, gesture)

                if event is not None:
                    execute_gesture_command(side, event)

                display_command = command if command else "WAITING"

                if side == "Left":
                    y_position = 155
                    color = (0, 255, 255)
                else:
                    y_position = 235
                    color = (255, 200, 0)

                cv2.putText(
                    frame,
                    f"{side}: {gesture}",
                    (10, y_position),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.58,
                    color,
                    2
                )
                cv2.putText(
                    frame,
                    f"CMD: {display_command}",
                    (10, y_position + 27),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.48,
                    color,
                    1
                )

            # ==================================
            # 14. REAL-TIME POINTER & DRAWING
            # ==================================

            if predictions["Right"] == "POINTING" and "Right" in detected_hands:
                pointing_miss_count = 0
                index_tip = detected_hands["Right"].landmark[8]
                move_pointer(index_tip)

                cv2.putText(
                    frame,
                    "POINTER ACTIVE",
                    (10, 315),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    (0, 255, 0),
                    2
                )

                if controller.annotation_enabled:
                    mode_label = (
                        "ERASER ACTIVE"
                        if controller.active_tool == "ERASER"
                        else "DRAWING ACTIVE"
                    )
                    mode_color = (
                        (0, 140, 255)
                        if controller.active_tool == "ERASER"
                        else (0, 255, 255)
                    )
                    cv2.putText(
                        frame,
                        mode_label,
                        (10, 345),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.6,
                        mode_color,
                        2
                    )
            else:
                pointing_miss_count += 1
                if pointing_miss_count >= POINTING_RELEASE_FRAMES:
                    smooth_x = None
                    smooth_y = None
                    last_sent_x = None
                    last_sent_y = None
                    controller.release_mouse()

            # ==================================
            # 15. STATUS DUA TANGAN & FPS
            # ==================================

            now = time.perf_counter()
            dt = now - prev_time
            prev_time = now
            if dt > 0:
                fps = 0.85 * fps + 0.15 * (1.0 / dt)

            both_detected = all(
                predictions[side] != "NO HAND"
                for side in ("Left", "Right")
            )

            status = "DUAL HAND COMMAND ACTIVE" if both_detected else "SHOW BOTH HANDS"
            status_color = (0, 255, 0) if both_detected else (0, 0, 255)

            cv2.putText(
                frame,
                status,
                (10, 35),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.65,
                status_color,
                2
            )
            cv2.putText(
                frame,
                f"FPS: {fps:.1f}",
                (520, 35),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (0, 255, 0),
                2
            )
            cv2.putText(
                frame,
                "AIRCOMMAND STUDIO",
                (10, 75),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.65,
                (255, 255, 255),
                2
            )
            cv2.putText(
                frame,
                "LEFT HAND: PRESENTATION",
                (10, 385),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.45,
                (0, 255, 255),
                1
            )
            cv2.putText(
                frame,
                "RIGHT HAND: POINTER / DRAWING",
                (10, 410),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.45,
                (255, 200, 0),
                1
            )
            cv2.putText(
                frame,
                "PRESS Q TO QUIT",
                (10, 455),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                (255, 255, 255),
                1
            )

            # ==================================
            # 16. TAMPILAN WEBCAM & KELUAR
            # ==================================

            cv2.imshow("AirCommand Studio - Dual Hand Controller", frame)

            if (cv2.waitKey(1) & 0xFF) == ord("q"):
                print("\n[INFO] Menghentikan program...")
                break

except pyautogui.FailSafeException:
    print("\n[INFO] PyAutoGUI FailSafe diaktifkan.")
    print("[INFO] Program dihentikan demi keamanan.")

except Exception as error:
    print(f"\n[ERROR] Program mengalami masalah: {error}")

finally:
    try:
        controller.close()
    except Exception as error:
        print(f"[WARNING] Cleanup controller: {error}")
        try:
            controller.release_mouse()
        except Exception:
            pass

    camera.release()
    cv2.destroyAllWindows()

    print("\n===================================")
    print("AIRCOMMAND STUDIO")
    print("DUAL HAND CONTROLLER STOPPED")
    print("===================================")