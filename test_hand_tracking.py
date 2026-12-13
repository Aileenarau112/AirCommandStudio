
import cv2
import mediapipe as mp
import time

print("AIRCOMMAND STUDIO - HAND TRACKING")

# 1. Membuka webcam menggunakan MSMF
camera = cv2.VideoCapture(0, cv2.CAP_MSMF)

if not camera.isOpened():
    print("ERROR: Webcam tidak dapat dibuka!")
    exit()

# Mengatur resolusi kamera
camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

print("Webcam berhasil dibuka!")
print("Menunggu kamera siap...")

# Memberikan waktu kepada webcam
time.sleep(2)

# 2. Menyiapkan MediaPipe
mp_hands = mp.solutions.hands
mp_drawing = mp.solutions.drawing_utils

failed_reads = 0

# 3. Membuat sistem deteksi tangan
with mp_hands.Hands(
    static_image_mode=False,
    max_num_hands=1,
    model_complexity=1,
    min_detection_confidence=0.6,
    min_tracking_confidence=0.6
) as hands:

    while True:

        # Mengambil gambar dari webcam
        success, frame = camera.read()

        # Mencoba kembali jika frame gagal dibaca
        if not success or frame is None:

            failed_reads += 1

            if failed_reads >= 30:
                print("ERROR: Webcam gagal membaca gambar.")
                break

            time.sleep(0.1)
            continue

        failed_reads = 0

        # Membalik gambar seperti cermin
        frame = cv2.flip(frame, 1)

        # Mengubah BGR menjadi RGB
        rgb_frame = cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2RGB
        )

        # Memproses gambar dengan MediaPipe
        results = hands.process(rgb_frame)

        # 4. Menggambar titik landmark
        if results.multi_hand_landmarks:

            for hand_landmarks in results.multi_hand_landmarks:

                mp_drawing.draw_landmarks(
                    frame,
                    hand_landmarks,
                    mp_hands.HAND_CONNECTIONS
                )

            cv2.putText(
                frame,
                "HAND DETECTED - 21 LANDMARKS",
                (20, 40),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 255, 0),
                2
            )

        else:

            cv2.putText(
                frame,
                "SHOW YOUR HAND",
                (20, 40),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.8,
                (0, 0, 255),
                2
            )

        # 5. Menampilkan hasil
        cv2.imshow(
            "AirCommand Studio - Hand Tracking",
            frame
        )

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

# 6. Membersihkan perangkat
camera.release()
cv2.destroyAllWindows()

print("Hand Tracking selesai.")
