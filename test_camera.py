
import cv2
import time

print("AIRCOMMAND STUDIO - MSMF CAMERA TEST")

# Menggunakan backend Media Foundation
camera = cv2.VideoCapture(0, cv2.CAP_MSMF)

if not camera.isOpened():
    print("ERROR: Kamera tidak berhasil dibuka!")
    exit()

print("Kamera berhasil dibuka.")
print("Menunggu kamera siap...")

# Mengatur resolusi kamera
camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

# Memberi waktu kamera untuk memulai
time.sleep(2)

while True:

    success, frame = camera.read()

    if not success or frame is None:
        print("Gagal membaca gambar dari kamera.")
        break

    frame = cv2.flip(frame, 1)

    cv2.imshow(
        "AirCommand Studio - MSMF Test",
        frame
    )

    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

camera.release()
cv2.destroyAllWindows()

print("Pengujian selesai.")
