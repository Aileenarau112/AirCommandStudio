# 🖐️ AirCommand Studio

**AI-Powered Dual-Hand Gesture Presentation System**  
*Present Smarter. Control Naturally.*

AirCommand Studio adalah aplikasi **Computer Vision** dan **Machine Learning** berbasis gestur dua tangan (*dual-hand gesture*) yang memungkinkan pengguna mengontrol slide Microsoft PowerPoint serta melakukan anotasi layar (*laser pointer*, menggambar, dan menghapus coretan) secara *real-time* menggunakan webcam.

---

## ✨ Fitur Utama

1. **Dual-Hand Gesture Control**
   - **Tangan Kiri**: Mengontrol navigasi dan jalannya presentasi PowerPoint.
   - **Tangan Kanan**: Menggerakkan pointer, mengaktifkan pulpen, mencoret slide, dan menghapus coretan.
2. **Low-Latency Pointer & Air Annotation (Windows `SendInput`)**
   - Menggunakan pemetaan area aktif, *exponential smoothing* *(perhalusan gerak kursor)*, dan sinyal mouse asli Windows (`SendInput`) agar coretan pulpen dan penghapus bekerja mulus di PowerPoint Slide Show.
3. **Interactive Streamlit Dashboard (`app.py`)**
   - **Overview & Showcase**: Ringkasan proyek, alur kerja AI, dan tabel pemetaan gestur.
   - **Presentation Studio**: Cek status jendela PowerPoint/Slide Show, upload & buka file `.pptx` dari folder `slides/`, slider sensitivitas, serta tombol **Start / Stop Controller**.
   - **AI Evaluation**: Grafik distribusi dataset, *confusion matrix*, *classification report* per gestur, dan fitur latih ulang model KNN.

---

## 🖐️ Pemetaan Gestur Dua Tangan

### Tangan Kiri — Kontrol Presentasi
| Gestur | Command | Shortcut / Aksi |
|---|---|---|
| `OPEN_PALM` | `NEXT_SLIDE` | Panah Kanan (`Right`) — Slide berikutnya |
| `FIST` | `PREVIOUS_SLIDE` | Panah Kiri (`Left`) — Slide sebelumnya |
| `THUMBS_UP` | `START_PRESENTATION` | `F5` — Mulai Slide Show |
| `V_SIGN` | `PAUSE_PRESENTATION` | `B` — Layar hitam / jeda presentasi |
| `POINTING` | `LASER_POINTER` | `Ctrl+L` — Aktifkan Laser Pointer |

### Tangan Kanan — Pointer & Air Annotation
| Gestur | Command | Shortcut / Aksi |
|---|---|---|
| `V_SIGN` | `DRAW_MODE` | `Ctrl+P` — Aktifkan mode pulpen |
| `FIST` | `ERASER_MODE` | `Ctrl+E` — Aktifkan mode penghapus |
| `OPEN_PALM` | `STOP_DRAWING` | `Ctrl+A` — Matikan mode gambar (kursor panah) |
| `THUMBS_UP` | `TOGGLE_ANNOTATION` | `Ctrl+P` / `Ctrl+A` — Toggle cepat mode anotasi |
| `POINTING` | `MOVE_POINTER` | Gerakkan pointer / coret / hapus mengikuti ujung telunjuk |

---

## 🧠 Arsitektur AI & Evaluasi Model

- **Deteksi Tangan**: MediaPipe Hands (21 landmark 3D per tangan → 63 fitur ternormalisasi relatif terhadap pergelangan tangan).
- **Algoritma Klasifikasi**: Pipeline `StandardScaler` + **K-Nearest Neighbors (KNN)** (`n_neighbors=5`, `weights="distance"`, metrik Euclidean) terpisah untuk tangan kiri dan kanan.
- **Dataset**: `data/gestures_two_hands.csv` — total **1.000 sampel** (500 Tangan Kiri + 500 Tangan Kanan, seimbang 100 sampel per gestur).
- **Hasil Pengujian** *(80% train / 20% test, stratified split, `random_state=42`)*:
  - **Model Left Hand (`models/knn_left.joblib`)**: Akurasi **99.00%**
  - **Model Right Hand (`models/knn_right.joblib`)**: Akurasi **98.00%**

---

## 📁 Struktur Proyek

```text
AirCommandStudio/
├── app.py                          # Aplikasi dashboard utama Streamlit
├── requirements.txt                # Daftar dependensi Python
├── collect_gestures_two_hands.py   # Script pengumpulan dataset dua tangan
├── data/
│   └── gestures_two_hands.csv      # Dataset 1.000 sampel gestur dua tangan
├── models/
│   ├── knn_left.joblib             # Model KNN terlatih (Tangan Kiri)
│   └── knn_right.joblib            # Model KNN terlatih (Tangan Kanan)
├── modules/
│   ├── gesture_commands.py         # Pemetaan gestur & stabilizer frame
│   ├── presentation_controller.py  # Kontrol PowerPoint & Windows SendInput
│   ├── test_dual_hand_commands.py  # Engine real-time webcam & dual-hand controller
│   └── train_knn.py                # Script pelatihan & evaluasi model KNN
└── slides/                         # Folder penyimpanan file presentasi (.pptx)
```

---

## 🚀 Cara Menjalankan

### 1. Aktifkan Virtual Environment & Install Dependensi
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2. Jalankan Aplikasi Dashboard (Disarankan)
```powershell
streamlit run app.py
```
Buka browser di `http://localhost:8501`, masuk ke menu **Presentation Studio**, pastikan PowerPoint sudah terbuka, lalu klik **Start Gesture Controller**.

### 3. Menjalankan Controller Langsung via Terminal (Opsional)
```powershell
python modules/test_dual_hand_commands.py
```
Tekan tombol **`Q`** pada jendela webcam untuk menghentikan controller.

---

## 🛠️ Teknologi yang Digunakan

- **Python**
- **OpenCV** & **MediaPipe** (Computer Vision & Hand Landmark Tracking)
- **Scikit-learn**, **NumPy**, **Pandas**, **Joblib** (Machine Learning KNN)
- **PyAutoGUI**, **PyGetWindow**, **Win32 `SendInput`** (Kontrol PowerPoint & Mouse)
- **Streamlit** & **Matplotlib** (Antarmuka Dashboard & Visualisasi Evaluasi)