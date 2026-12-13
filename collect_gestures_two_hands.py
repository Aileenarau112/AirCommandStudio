
import cv2
import mediapipe as mp
import csv
import os
import time

# ==========================================
# 1. PENGATURAN DATASET DUA TANGAN
# ==========================================

DATA_FOLDER = "data"
CSV_PATH = os.path.join(
    DATA_FOLDER,
    "gestures_two_hands.csv"
)

os.makedirs(DATA_FOLDER, exist_ok=True)

GESTURES = {
    1: "OPEN_PALM",
    2: "FIST",
    3: "THUMBS_UP",
    4: "V_SIGN",
    5: "POINTING"
}

LEFT_KEYS = {
    ord("1"): "OPEN_PALM",
    ord("2"): "FIST",
    ord("3"): "THUMBS_UP",
    ord("4"): "V_SIGN",
    ord("5"): "POINTING"
}

RIGHT_KEYS = {
    ord("6"): "OPEN_PALM",
    ord("7"): "FIST",
    ord("8"): "THUMBS_UP",
    ord("9"): "V_SIGN",
    ord("0"): "POINTING"
}

MAX_SAMPLES = 100
CAPTURE_INTERVAL = 0.1

HEADER = ["hand", "label"] + [
    f"feature_{i}" for i in range(63)
]

# ==========================================
# 2. MENYIAPKAN DATASET
# ==========================================

counts = {
    "Left": {
        gesture: 0 for gesture in GESTURES.values()
    },
    "Right": {
        gesture: 0 for gesture in GESTURES.values()
    }
}

file_exists = (
    os.path.exists(CSV_PATH)
    and os.path.getsize(CSV_PATH) > 0
)

if file_exists:

    with open(
        CSV_PATH,
        "r",
        newline="",
        encoding="utf-8"
    ) as existing_file:

        reader = csv.DictReader(existing_file)

        if reader.fieldnames != HEADER:
            print("Format dataset tidak sesuai!")
            print("Periksa file:", CSV_PATH)
            raise SystemExit

        for row in reader:

            hand = row["hand"]
            label = row["label"]

            if hand in counts and label in counts[hand]:
                counts[hand][label] += 1

else:

    with open(
        CSV_PATH,
        "w",
        newline="",
        encoding="utf-8"
    ) as new_file:

        writer_new = csv.writer(new_file)
        writer_new.writerow(HEADER)

csv_file = open(
    CSV_PATH,
    "a",
    newline="",
    encoding="utf-8"
)

writer = csv.writer(csv_file)

# ==========================================
# 3. MENGAKTIFKAN WEBCAM
# ==========================================

camera = cv2.VideoCapture(
    0,
    cv2.CAP_MSMF
)

if not camera.isOpened():

    print("ERROR: Webcam tidak dapat dibuka!")
    csv_file.close()
    raise SystemExit

camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

time.sleep(2)

print("AIRCOMMAND STUDIO - DUAL HAND COLLECTOR")
print("Webcam berhasil diaktifkan!")

# ==========================================
# 4. MENYIAPKAN MEDIAPIPE
# ==========================================

mp_hands = mp.solutions.hands
mp_drawing = mp.solutions.drawing_utils

selected_left = None
selected_right = None

recording = False
last_capture = 0

# ==========================================
# 5. FUNGSI EKSTRAKSI LANDMARK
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

    return features


# ==========================================
# 6. PROSES DETEKSI DUA TANGAN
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

        # Membalik gambar seperti cermin
        frame = cv2.flip(frame, 1)

        rgb_frame = cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2RGB
        )

        results = hands.process(rgb_frame)

        # Menyimpan fitur kedua tangan
        hand_data = {}

        # ----------------------------------
        # MENGENALI TANGAN KIRI DAN KANAN
        # ----------------------------------

        if (
            results.multi_hand_landmarks
            and results.multi_handedness
        ):

            for hand_landmarks, handedness in zip(
                results.multi_hand_landmarks,
                results.multi_handedness
            ):

                side = handedness.classification[0].label

                mp_drawing.draw_landmarks(
                    frame,
                    hand_landmarks,
                    mp_hands.HAND_CONNECTIONS
                )

                # Mengambil posisi pergelangan tangan
                wrist = hand_landmarks.landmark[0]

                height, width, _ = frame.shape

                cx = int(wrist.x * width)
                cy = int(wrist.y * height)

                cv2.putText(
                    frame,
                    side.upper(),
                    (max(10, cx - 40), max(25, cy - 20)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    (0, 255, 255),
                    2
                )

                if side in ("Left", "Right") and side not in hand_data:

                    hand_data[side] = extract_features(
                        hand_landmarks
                    )

        # ==================================
        # 7. MENYIMPAN DATA KEDUA TANGAN
        # ==================================

        now = time.time()

        both_hands_detected = (
            "Left" in hand_data
            and "Right" in hand_data
        )

        if (
            recording
            and selected_left is not None
            and selected_right is not None
            and both_hands_detected
            and now - last_capture >= CAPTURE_INTERVAL
        ):

            targets = {
                "Left": selected_left,
                "Right": selected_right
            }

            saved_any = False

            for side, label in targets.items():

                if counts[side][label] < MAX_SAMPLES:

                    writer.writerow(
                        [side, label] + hand_data[side]
                    )

                    counts[side][label] += 1
                    saved_any = True

            if saved_any:

                csv_file.flush()
                last_capture = now

            # Memeriksa target kedua tangan
            completed = all(
                counts[side][label] >= MAX_SAMPLES
                for side, label in targets.items()
            )

            if completed:

                recording = False

                print("Kedua gestur berhasil direkam!")
                print("Left:", selected_left)
                print("Right:", selected_right)

        # ==================================
        # 8. TAMPILAN INFORMASI
        # ==================================

        cv2.putText(
            frame,
            "LEFT: 1-5 | RIGHT: 6-0",
            (10, 25),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.65,
            (255, 255, 255),
            2
        )

        cv2.putText(
            frame,
            "R: RECORD | Q: QUIT",
            (10, 50),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.65,
            (255, 255, 255),
            2
        )

        left_count = (
            counts["Left"][selected_left]
            if selected_left else 0
        )

        right_count = (
            counts["Right"][selected_right]
            if selected_right else 0
        )

        cv2.putText(
            frame,
            f"LEFT: {selected_left or 'NONE'} "
            f"({left_count}/{MAX_SAMPLES})",
            (10, 90),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (0, 255, 255),
            2
        )

        cv2.putText(
            frame,
            f"RIGHT: {selected_right or 'NONE'} "
            f"({right_count}/{MAX_SAMPLES})",
            (10, 120),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (255, 200, 0),
            2
        )

        status = "ON" if recording else "OFF"

        cv2.putText(
            frame,
            f"RECORDING: {status}",
            (10, 155),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 255, 0) if recording else (0, 0, 255),
            2
        )

        detection_text = (
            "BOTH HANDS DETECTED"
            if both_hands_detected
            else "SHOW BOTH HANDS"
        )

        cv2.putText(
            frame,
            detection_text,
            (10, 190),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.65,
            (0, 255, 0) if both_hands_detected else (0, 0, 255),
            2
        )

        cv2.imshow(
            "AirCommand Studio - Dual Hand Collector",
            frame
        )

        # ==================================
        # 9. KONTROL KEYBOARD
        # ==================================

        key = cv2.waitKey(1) & 0xFF

        # Memilih gestur tangan kiri
        if key in LEFT_KEYS:

            recording = False

            selected_left = LEFT_KEYS[key]

            print(
                "Left Hand:",
                selected_left
            )

        # Memilih gestur tangan kanan
        elif key in RIGHT_KEYS:

            recording = False

            selected_right = RIGHT_KEYS[key]

            print(
                "Right Hand:",
                selected_right
            )

        # Memulai atau menghentikan rekaman
        elif key == ord("r"):

            if selected_left is None or selected_right is None:

                print("Pilih gestur untuk kedua tangan dahulu!")

            elif not recording:

                if (
                    left_count >= MAX_SAMPLES
                    and right_count >= MAX_SAMPLES
                ):

                    print("Kedua target sudah terpenuhi!")

                else:

                    recording = True
                    last_capture = 0

                    print("DUAL HAND RECORDING ON")

            else:

                recording = False

                print("Recording OFF")

        # Keluar dari program
        elif key == ord("q"):

            break

# ==========================================
# 10. MENUTUP PROGRAM
# ==========================================

camera.release()
csv_file.close()
cv2.destroyAllWindows()

print("Dual Hand Data Collection selesai!")
print("Dataset tersimpan di:", CSV_PATH)
