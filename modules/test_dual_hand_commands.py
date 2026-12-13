
import cv2
import mediapipe as mp
import joblib
import numpy as np
import pandas as pd
import pyautogui

from pathlib import Path

from gesture_commands import (
    GestureCommandMapper,
    get_command
)

from presentation_controller import PresentationController


# ==========================================
# AIRCOMMAND STUDIO
# DUAL HAND PRESENTATION CONTROLLER
# FINAL UPGRADED VERSION
# ==========================================


# ==========================================
# 1. KONFIGURASI
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent
MODEL_FOLDER = BASE_DIR / "models"

CAMERA_INDEX = 0

FRAME_WIDTH = 640
FRAME_HEIGHT = 480

STABLE_FRAMES = 4

SMOOTHING_FACTOR = 0.55
MIN_POINTER_DISTANCE = 2

pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.01

cv2.setUseOptimized(True)


# ==========================================
# 2. LOAD MODEL KNN
# ==========================================

try:

    models = {
        "Left": joblib.load(
            MODEL_FOLDER / "knn_left.joblib"
        ),

        "Right": joblib.load(
            MODEL_FOLDER / "knn_right.joblib"
        )
    }

    print("[OK] Kedua model KNN berhasil dimuat!")

except Exception as error:

    print("[ERROR] Gagal memuat model:", error)
    raise SystemExit


# ==========================================
# 3. COMMAND CONTROLLER
# ==========================================

command_mapper = GestureCommandMapper(
    stable_frames=STABLE_FRAMES
)

controller = PresentationController()

print("[OK] Gesture Mapper berhasil dimuat!")
print("[OK] Presentation Controller berhasil dimuat!")


# ==========================================
# 4. MEDIAPIPE
# ==========================================

mp_hands = mp.solutions.hands
mp_drawing = mp.solutions.drawing_utils


# ==========================================
# 5. EKSTRAKSI FITUR
# ==========================================

def extract_features(hand_landmarks):

    landmarks = hand_landmarks.landmark
    wrist = landmarks[0]

    raw_features = []

    for point in landmarks:

        x = point.x - wrist.x
        y = point.y - wrist.y
        z = point.z - wrist.z

        raw_features.append((x, y, z))

    scale = max(
        max(
            abs(value)
            for point in raw_features
            for value in point
        ),
        0.000001
    )

    features = [
        value / scale
        for point in raw_features
        for value in point
    ]

    return np.array(
        features,
        dtype=np.float32
    ).reshape(1, -1)


# ==========================================
# 6. DETEKSI NAMA FITUR MODEL
# ==========================================

def get_model_feature_names(model):

    feature_names = getattr(
        model,
        "feature_names_in_",
        None
    )

    if feature_names is not None:
        return feature_names

    named_steps = getattr(
        model,
        "named_steps",
        {}
    )

    for step in named_steps.values():

        feature_names = getattr(
            step,
            "feature_names_in_",
            None
        )

        if feature_names is not None:
            return feature_names

    return None


# ==========================================
# 7. PREDIKSI GESTUR KNN
# ==========================================

def predict_gesture(model, features):

    features = np.asarray(
        features,
        dtype=np.float32
    ).reshape(1, -1)

    feature_names = get_model_feature_names(model)

    if feature_names is not None:

        if len(feature_names) != features.shape[1]:

            raise ValueError(
                "Jumlah fitur tidak sesuai dengan model!"
            )

        input_data = pd.DataFrame(
            features,
            columns=feature_names
        )

    else:

        input_data = features

    prediction = model.predict(input_data)[0]

    return prediction


# ==========================================
# 8. EKSEKUSI COMMAND
# ==========================================

def execute_gesture_command(side, event):

    print(
        f"\n[COMMAND] {side}: {event}"
    )

    try:

        result = controller.execute(event)

        if result:

            print(
                f"[SUCCESS] Command executed: {event}"
            )

    except pyautogui.FailSafeException:

        raise

    except Exception as error:

        print(
            f"[ERROR] Command gagal: {error}"
        )


# ==========================================
# 9. POINTER CONFIGURATION
# ==========================================

screen_width, screen_height = pyautogui.size()

smooth_x = None
smooth_y = None


# ==========================================
# 10. POINTER MOVEMENT
# ==========================================

def move_pointer(index_tip):

    global smooth_x, smooth_y

    target_x = int(
        index_tip.x * (screen_width - 1)
    )

    target_y = int(
        index_tip.y * (screen_height - 1)
    )

    target_x = np.clip(
        target_x,
        0,
        screen_width - 1
    )

    target_y = np.clip(
        target_y,
        0,
        screen_height - 1
    )

    if smooth_x is None:

        smooth_x = target_x
        smooth_y = target_y

    else:

        smooth_x = int(
            (1 - SMOOTHING_FACTOR) * smooth_x
            + SMOOTHING_FACTOR * target_x
        )

        smooth_y = int(
            (1 - SMOOTHING_FACTOR) * smooth_y
            + SMOOTHING_FACTOR * target_y
        )

    current_x, current_y = pyautogui.position()

    if (

        abs(smooth_x - current_x) > MIN_POINTER_DISTANCE

        or abs(smooth_y - current_y) > MIN_POINTER_DISTANCE

    ):

        controller.move_pointer(
            smooth_x,
            smooth_y
        )


# ==========================================
# 11. MEMBUKA WEBCAM
# ==========================================

camera = cv2.VideoCapture(
    CAMERA_INDEX,
    cv2.CAP_MSMF
)

if not camera.isOpened():

    camera.release()

    print("[INFO] Mencoba DirectShow...")

    camera = cv2.VideoCapture(
        CAMERA_INDEX,
        cv2.CAP_DSHOW
    )

if not camera.isOpened():

    print("[ERROR] Webcam tidak dapat dibuka!")

    camera.release()

    raise SystemExit


camera.set(
    cv2.CAP_PROP_FRAME_WIDTH,
    FRAME_WIDTH
)

camera.set(
    cv2.CAP_PROP_FRAME_HEIGHT,
    FRAME_HEIGHT
)

camera.set(
    cv2.CAP_PROP_BUFFERSIZE,
    1
)

print("[OK] Webcam aktif!")
print("[INFO] Tekan Q untuk keluar.")


# ==========================================
# 12. REAL-TIME GESTURE RECOGNITION
# ==========================================

try:

    with mp_hands.Hands(

        static_image_mode=False,

        max_num_hands=2,

        model_complexity=0,

        min_detection_confidence=0.6,

        min_tracking_confidence=0.6

    ) as hands:

        while True:

            # ----------------------------------
            # MEMBACA FRAME
            # ----------------------------------

            success, frame = camera.read()

            if not success:

                print("[ERROR] Gagal membaca webcam!")
                break

            frame = cv2.flip(frame, 1)

            frame_height, frame_width = frame.shape[:2]

            rgb_frame = cv2.cvtColor(
                frame,
                cv2.COLOR_BGR2RGB
            )

            results = hands.process(rgb_frame)

            predictions = {
                "Left": "NO HAND",
                "Right": "NO HAND"
            }

            detected_hands = {}


            # ==================================
            # 13. DETEKSI DUA TANGAN
            # ==================================

            if (

                results.multi_hand_landmarks

                and results.multi_handedness

            ):

                for hand_landmarks, handedness in zip(

                    results.multi_hand_landmarks,

                    results.multi_handedness

                ):

                    side = (
                        handedness.classification[0].label
                    )

                    if side not in models:
                        continue

                    detected_hands[side] = hand_landmarks

                    mp_drawing.draw_landmarks(
                        frame,
                        hand_landmarks,
                        mp_hands.HAND_CONNECTIONS
                    )

                    features = extract_features(
                        hand_landmarks
                    )

                    prediction = predict_gesture(
                        models[side],
                        features
                    )

                    predictions[side] = prediction


            # ==================================
            # 14. EKSEKUSI COMMAND
            # ==================================

            for side in ("Left", "Right"):

                gesture = predictions[side]

                command = get_command(
                    side,
                    gesture
                )

                event = command_mapper.update(
                    side,
                    gesture
                )

                if event is not None:

                    execute_gesture_command(
                        side,
                        event
                    )

                display_command = (
                    command if command else "WAITING"
                )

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
            # 15. REAL-TIME POINTER & DRAWING
            # ==================================

            if (

                predictions["Right"] == "POINTING"

                and "Right" in detected_hands

            ):

                landmarks = (
                    detected_hands["Right"].landmark
                )

                index_tip = landmarks[8]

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

                # Indikator drawing

                if controller.annotation_enabled:

                    cv2.putText(
                        frame,
                        "DRAWING ACTIVE",
                        (10, 345),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.6,
                        (0, 255, 255),
                        2
                    )

            else:

                # PENTING:
                # Lepaskan mouse ketika POINTING berhenti.

                smooth_x = None
                smooth_y = None

                controller.release_mouse()


            # ==================================
            # 16. STATUS DUA TANGAN
            # ==================================

            both_detected = all(
                predictions[side] != "NO HAND"
                for side in ("Left", "Right")
            )

            if both_detected:

                status = "DUAL HAND COMMAND ACTIVE"
                status_color = (0, 255, 0)

            else:

                status = "SHOW BOTH HANDS"
                status_color = (0, 0, 255)

            cv2.putText(
                frame,
                status,
                (10, 35),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.65,
                status_color,
                2
            )


            # ==================================
            # 17. INFORMASI AIRCOMMAND
            # ==================================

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
            # 18. TAMPILAN WEBCAM
            # ==================================

            cv2.imshow(
                "AirCommand Studio - Dual Hand Controller",
                frame
            )


            # ==================================
            # 19. KONTROL KELUAR
            # ==================================

            key = cv2.waitKey(1) & 0xFF

            if key == ord("q"):

                print(
                    "\n[INFO] Menghentikan program..."
                )

                break


# ==========================================
# 20. PENANGANAN FAILSAFE
# ==========================================

except pyautogui.FailSafeException:

    print(
        "\n[INFO] PyAutoGUI FailSafe diaktifkan."
    )

    print(
        "[INFO] Program dihentikan demi keamanan."
    )


except Exception as error:

    print(
        f"\n[ERROR] Program mengalami masalah: {error}"
    )


# ==========================================
# 21. CLEANUP
# ==========================================

finally:

    # Pastikan mouse tidak tertahan.

    try:

        controller.close()

    except Exception as error:

        print(
            f"[WARNING] Cleanup controller: {error}"
        )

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
