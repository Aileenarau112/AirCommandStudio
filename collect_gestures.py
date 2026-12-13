
import cv2
import mediapipe as mp
import csv
import os
import time

# ==========================================
# 1. PENGATURAN DATASET
# ==========================================

DATA_FOLDER = "data"
CSV_PATH = os.path.join(DATA_FOLDER, "gestures.csv")

os.makedirs(DATA_FOLDER, exist_ok=True)

GESTURES = {
    1: "OPEN_PALM",
    2: "FIST",
    3: "THUMBS_UP",
    4: "V_SIGN",
    5: "POINTING"
}

MAX_SAMPLES = 100
CAPTURE_INTERVAL = 0.1

# ==========================================
# 2. MENYIAPKAN FILE CSV
# ==========================================

file_exists = (
    os.path.exists(CSV_PATH)
    and os.path.getsize(CSV_PATH) > 0
)

csv_file = open(
    CSV_PATH,
    "a",
    newline="",
    encoding="utf-8"
)

writer = csv.writer(csv_file)

if not file_exists:
    header = ["label"] + [
        f"feature_{i}" for i in range(63)
    ]
    writer.writerow(header)

# ==========================================
# 3. MENGAKTIFKAN WEBCAM
# ==========================================

camera = cv2.VideoCapture(0, cv2.CAP_MSMF)

if not camera.isOpened():
    print("ERROR: Webcam tidak dapat dibuka!")
    csv_file.close()
    exit()

camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

time.sleep(2)

print("AIRCOMMAND STUDIO - DATA COLLECTOR")
print("Webcam berhasil diaktifkan!")

# ==========================================
# 4. MENYIAPKAN MEDIAPIPE
# ==========================================

mp_hands = mp.solutions.hands
mp_drawing = mp.solutions.drawing_utils

selected_label = None
recording = False

counts = {
    gesture: 0 for gesture in GESTURES.values()
}

last_capture = 0

# ==========================================
# 5. PROSES PENGUMPULAN DATA
# ==========================================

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

        frame = cv2.flip(frame, 1)

        rgb_frame = cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2RGB
        )

        results = hands.process(rgb_frame)

        # ----------------------------------
        # DETEKSI TANGAN
        # ----------------------------------

        if results.multi_hand_landmarks:

            hand_landmarks = results.multi_hand_landmarks[0]

            mp_drawing.draw_landmarks(
                frame,
                hand_landmarks,
                mp_hands.HAND_CONNECTIONS
            )

            # Mengambil koordinat 21 titik
            landmarks = hand_landmarks.landmark

            wrist = landmarks[0]

            raw_features = []

            for point in landmarks:

                x = point.x - wrist.x
                y = point.y - wrist.y
                z = point.z - wrist.z

                raw_features.append((x, y, z))

            # Normalisasi koordinat
            scale = max(
                max(abs(value) for point in raw_features
                    for value in point),
                0.000001
            )

            features = [
                value / scale
                for point in raw_features
                for value in point
            ]

            # ----------------------------------
            # MENYIMPAN DATASET
            # ----------------------------------

            if (
                recording
                and selected_label is not None
                and time.time() - last_capture >= CAPTURE_INTERVAL
            ):

                writer.writerow(
                    [selected_label] + features
                )

                csv_file.flush()

                counts[selected_label] += 1
                last_capture = time.time()

                if counts[selected_label] >= MAX_SAMPLES:

                    recording = False

                    print(
                        selected_label,
                        "selesai:",
                        MAX_SAMPLES,
                        "sampel"
                    )

        # ==================================
        # 6. TAMPILAN INFORMASI
        # ==================================

        cv2.putText(
            frame,
            "1: OPEN PALM | 2: FIST | 3: THUMBS UP",
            (10, 25),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.48,
            (255, 255, 255),
            1
        )

        cv2.putText(
            frame,
            "4: V SIGN | 5: POINTING | R: RECORD",
            (10, 50),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.48,
            (255, 255, 255),
            1
        )

        label_text = selected_label or "NONE"

        cv2.putText(
            frame,
            f"Selected: {label_text}",
            (10, 85),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.65,
            (0, 255, 255),
            2
        )

        status = "ON" if recording else "OFF"

        cv2.putText(
            frame,
            f"Recording: {status}",
            (10, 115),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.65,
            (0, 255, 0) if recording else (0, 0, 255),
            2
        )

        if selected_label is not None:

            cv2.putText(
                frame,
                f"Samples: {counts[selected_label]}/{MAX_SAMPLES}",
                (10, 150),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.65,
                (255, 255, 0),
                2
            )

        cv2.imshow(
            "AirCommand Studio - Dataset Collector",
            frame
        )

        # ==================================
        # 7. KONTROL KEYBOARD
        # ==================================

        key = cv2.waitKey(1) & 0xFF

        if key in [ord(str(i)) for i in range(1, 6)]:

            recording = False

            number = int(chr(key))
            selected_label = GESTURES[number]

            print("Gestur dipilih:", selected_label)

        elif key == ord("r"):

            if selected_label is None:

                print("Pilih gestur terlebih dahulu!")

            else:

                recording = not recording
                last_capture = 0

                print(
                    "Recording:",
                    "ON" if recording else "OFF"
                )

        elif key == ord("q"):
            break

# ==========================================
# 8. MENUTUP PROGRAM
# ==========================================

camera.release()
csv_file.close()
cv2.destroyAllWindows()

print("Pengumpulan dataset selesai!")
print("Dataset tersimpan di:", CSV_PATH)
