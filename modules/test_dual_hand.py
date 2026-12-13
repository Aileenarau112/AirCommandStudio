
import cv2
import mediapipe as mp
import joblib
import numpy as np

from pathlib import Path

# ==========================================
# 1. PENGATURAN PATH MODEL
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent

MODEL_FOLDER = BASE_DIR / "models"

LEFT_MODEL_PATH = MODEL_FOLDER / "knn_left.joblib"
RIGHT_MODEL_PATH = MODEL_FOLDER / "knn_right.joblib"

# ==========================================
# 2. MEMUAT MODEL KNN
# ==========================================

print("=" * 50)
print("AIRCOMMAND STUDIO - DUAL HAND RECOGNITION")
print("=" * 50)

if not LEFT_MODEL_PATH.exists():
    raise FileNotFoundError(
        "Model tangan kiri tidak ditemukan!"
    )

if not RIGHT_MODEL_PATH.exists():
    raise FileNotFoundError(
        "Model tangan kanan tidak ditemukan!"
    )

left_model = joblib.load(LEFT_MODEL_PATH)
right_model = joblib.load(RIGHT_MODEL_PATH)

models = {
    "Left": left_model,
    "Right": right_model
}

print("Model KNN kiri berhasil dimuat!")
print("Model KNN kanan berhasil dimuat!")

# ==========================================
# 3. MENYIAPKAN MEDIAPIPE
# ==========================================

mp_hands = mp.solutions.hands
mp_drawing = mp.solutions.drawing_utils

# ==========================================
# 4. EKSTRAKSI FITUR LANDMARK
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

    return np.array(features).reshape(1, -1)

# ==========================================
# 5. MENGAKTIFKAN WEBCAM
# ==========================================

camera = cv2.VideoCapture(
    0,
    cv2.CAP_MSMF
)

if not camera.isOpened():

    print("ERROR: Webcam tidak dapat dibuka!")
    raise SystemExit

camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

print("\nWebcam berhasil diaktifkan!")
print("Arahkan kedua tangan ke kamera.")
print("Tekan Q untuk keluar.")

# ==========================================
# 6. REAL-TIME HAND RECOGNITION
# ==========================================

try:

    with mp_hands.Hands(
        static_image_mode=False,
        max_num_hands=2,
        model_complexity=1,
        min_detection_confidence=0.6,
        min_tracking_confidence=0.6
    ) as hands:

        while True:

            success, frame = camera.read()

            if not success:

                print("Gagal membaca webcam!")
                break

            # Membalik gambar seperti cermin

            frame = cv2.flip(frame, 1)

            rgb_frame = cv2.cvtColor(
                frame,
                cv2.COLOR_BGR2RGB
            )

            results = hands.process(rgb_frame)

            predictions = {
                "Left": "NO HAND",
                "Right": "NO HAND"
            }

            # ----------------------------------
            # DETEKSI DAN PREDIKSI DUA TANGAN
            # ----------------------------------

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

                    # Menggambar landmark

                    mp_drawing.draw_landmarks(
                        frame,
                        hand_landmarks,
                        mp_hands.HAND_CONNECTIONS
                    )

                    # Ekstraksi fitur

                    features = extract_features(
                        hand_landmarks
                    )

                    # Prediksi menggunakan model sesuai tangan

                    prediction = models[side].predict(
                        features
                    )[0]

                    predictions[side] = prediction

                    # Menampilkan label di dekat tangan

                    wrist = hand_landmarks.landmark[0]

                    height, width, _ = frame.shape

                    cx = int(wrist.x * width)
                    cy = int(wrist.y * height)

                    cv2.putText(
                        frame,
                        f"{side}: {prediction}",
                        (max(10, cx - 50), max(25, cy - 25)),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.65,
                        (0, 255, 0),
                        2
                    )

            # ==================================
            # 7. TAMPILAN HASIL PREDIKSI
            # ==================================

            cv2.putText(
                frame,
                f"LEFT HAND: {predictions['Left']}",
                (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.65,
                (0, 255, 255),
                2
            )

            cv2.putText(
                frame,
                f"RIGHT HAND: {predictions['Right']}",
                (10, 65),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.65,
                (255, 200, 0),
                2
            )

            both_detected = (
                predictions["Left"] != "NO HAND"
                and predictions["Right"] != "NO HAND"
            )

            status = (
                "BOTH HANDS RECOGNIZED"
                if both_detected
                else "SHOW BOTH HANDS"
            )

            cv2.putText(
                frame,
                status,
                (10, 110),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.65,
                (0, 255, 0) if both_detected else (0, 0, 255),
                2
            )

            cv2.putText(
                frame,
                "PRESS Q TO QUIT",
                (10, 450),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                (255, 255, 255),
                1
            )

            cv2.imshow(
                "AirCommand Studio - AI Recognition",
                frame
            )

            # ==================================
            # 8. KONTROL KEYBOARD
            # ==================================

            key = cv2.waitKey(1) & 0xFF

            if key == ord("q"):
                break

finally:

    camera.release()
    cv2.destroyAllWindows()

    print("\nAirCommand Studio Recognition selesai!")
