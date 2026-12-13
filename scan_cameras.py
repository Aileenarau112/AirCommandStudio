
import cv2
import time

print("AIRCOMMAND STUDIO - CAMERA SCANNER")
print("Mencari perangkat kamera...\n")

# Memeriksa kamera dengan index 0 sampai 5
for index in range(6):

    print(f"Memeriksa Camera Index {index}...")

    camera = cv2.VideoCapture(index, cv2.CAP_DSHOW)

    if not camera.isOpened():
        print(f"Camera {index}: Tidak tersedia\n")
        camera.release()
        continue

    start_time = time.time()
    got_frame = False

    while time.time() - start_time < 3:

        success, frame = camera.read()

        if success and frame is not None:

            got_frame = True

            frame = cv2.flip(frame, 1)

            cv2.putText(
                frame,
                f"CAMERA INDEX: {index}",
                (20, 40),
                cv2.FONT_HERSHEY_SIMPLEX,
                1,
                (0, 255, 0),
                2
            )

            cv2.imshow(
                "AirCommand Studio - Camera Scanner",
                frame
            )

            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

        else:
            cv2.waitKey(50)

    if got_frame:
        print(f"Camera {index}: Berhasil menampilkan video!")
    else:
        print(f"Camera {index}: Tidak menghasilkan gambar.")

    camera.release()
    cv2.destroyAllWindows()

    print()

print("Pemeriksaan kamera selesai.")
