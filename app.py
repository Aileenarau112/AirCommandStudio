import html
import os
import subprocess
import sys
from pathlib import Path

import streamlit as st
from modules.gesture_commands import LEFT_COMMANDS, RIGHT_COMMANDS


# ==========================================
# 1. KONFIGURASI HALAMAN & PATH
# ==========================================

st.set_page_config(
    page_title="AirCommand Studio",
    page_icon="🖐️",
    layout="wide"
)

BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR / "data" / "gestures_two_hands.csv"
MODEL_DIR = BASE_DIR / "models"
SLIDES_DIR = BASE_DIR / "slides"
CONTROLLER_SCRIPT = BASE_DIR / "modules" / "test_dual_hand_commands.py"
TRAIN_SCRIPT = BASE_DIR / "modules" / "train_knn.py"

SLIDES_DIR.mkdir(parents=True, exist_ok=True)

GESTURES = ["OPEN_PALM", "FIST", "THUMBS_UP", "V_SIGN", "POINTING"]
FEATURE_COLUMNS = [f"feature_{i}" for i in range(63)]

COMMAND_DESCRIPTIONS = {
    "NEXT_SLIDE": "Pindah ke slide berikutnya (Panah Kanan)",
    "PREVIOUS_SLIDE": "Kembali ke slide sebelumnya (Panah Kiri)",
    "START_PRESENTATION": "Mulai PowerPoint Slide Show (F5)",
    "PAUSE_PRESENTATION": "Layar hitam / jeda presentasi (B)",
    "LASER_POINTER": "Aktifkan Laser Pointer (Ctrl+L)",
    "STOP_DRAWING": "Matikan mode gambar / kembali ke kursor panah (Ctrl+A)",
    "ERASER_MODE": "Aktifkan mode penghapus coretan (Ctrl+E)",
    "TOGGLE_ANNOTATION": "Hidup/matikan mode anotasi cepat (Ctrl+P / Ctrl+A)",
    "DRAW_MODE": "Aktifkan pulpen untuk mencoret slide (Ctrl+P)",
    "MOVE_POINTER": "Gerakkan pointer / coret / hapus mengikuti ujung telunjuk"
}


# ==========================================
# 2. DESAIN APLIKASI
# ==========================================

st.markdown("""
<style>
    .block-container {
        padding-top: 1.8rem;
        padding-bottom: 2rem;
    }

    .hero {
        background: linear-gradient(120deg, #101C2C, #174A78);
        padding: 32px 36px;
        border-radius: 18px;
        color: white;
        margin-bottom: 24px;
    }

    .hero h1 {
        color: white;
        font-size: 40px;
        margin-bottom: 4px;
    }

    .hero p {
        color: #C7DFF5;
        font-size: 16px;
        margin-bottom: 6px;
    }

    .status-badge {
        display: inline-block;
        padding: 6px 14px;
        border-radius: 999px;
        font-weight: 600;
        font-size: 13px;
        margin-right: 8px;
    }

    .badge-ok {
        background-color: #E6F7EE;
        color: #137333;
        border: 1px solid #A8E0BE;
    }

    .badge-warn {
        background-color: #FEF3E6;
        color: #B06000;
        border: 1px solid #F7D3A3;
    }

    .styled-table-wrap {
        width: 100%;
        overflow-x: auto;
        border-radius: 10px;
        border: 1px solid #DCE6F2;
        margin-top: 8px;
    }

    .styled-table {
        width: 100%;
        border-collapse: collapse;
        font-size: 14px;
    }

    .styled-table thead th {
        background-color: #174A78;
        color: white;
        text-align: left;
        padding: 10px 12px;
        font-weight: 600;
    }

    .styled-table tbody td {
        padding: 9px 12px;
        border-top: 1px solid #E8EEF5;
        color: #1F2937;
    }

    .styled-table tbody tr:nth-child(even) {
        background-color: #F7FAFD;
    }
</style>
""", unsafe_allow_html=True)


# ==========================================
# 3. HELPER RINGAN (TANPA LIBRARY BERAT)
# ==========================================

def render_table(headers, rows):
    header_html = "".join(
        f"<th>{html.escape(str(col))}</th>"
        for col in headers
    )
    rows_html = []
    for row in rows:
        cells = "".join(
            f"<td>{html.escape(str(val))}</td>"
            for val in row
        )
        rows_html.append(f"<tr>{cells}</tr>")

    table_html = (
        '<div class="styled-table-wrap">'
        '<table class="styled-table">'
        f"<thead><tr>{header_html}</tr></thead>"
        f"<tbody>{''.join(rows_html)}</tbody>"
        "</table></div>"
    )
    st.markdown(table_html, unsafe_allow_html=True)


@st.cache_data(show_spinner=False)
def count_dataset_samples():
    if not DATA_PATH.exists():
        return 0
    with DATA_PATH.open("r", encoding="utf-8", errors="ignore") as f:
        return max(0, sum(1 for _ in f) - 1)


def is_controller_running():
    proc = st.session_state.get("controller_proc")
    if proc is None:
        return False
    if proc.poll() is not None:
        st.session_state["controller_proc"] = None
        return False
    return True


def start_controller(camera_idx, smoothing, stable_frames, margin):
    if is_controller_running():
        return
    cmd = [
        sys.executable,
        str(CONTROLLER_SCRIPT),
        "--camera", str(camera_idx),
        "--smoothing", f"{smoothing:.2f}",
        "--stable-frames", str(stable_frames),
        "--margin", f"{margin:.2f}"
    ]
    st.session_state["controller_proc"] = subprocess.Popen(cmd, cwd=str(BASE_DIR))


def stop_controller():
    proc = st.session_state.get("controller_proc")
    if proc is not None and proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            proc.kill()
    st.session_state["controller_proc"] = None


def check_powerpoint_status():
    try:
        import pygetwindow as gw
        titles = [w.title.strip() for w in gw.getAllWindows() if w.title.strip()]
        ppt_windows = [t for t in titles if "powerpoint" in t.lower()]
        slideshow_windows = [
            t for t in titles
            if any(k in t.lower() for k in ("slide show", "slideshow", "peragaan slide"))
        ]
        return ppt_windows, slideshow_windows
    except Exception:
        return [], []


# ==========================================
# 4. HELPER EVALUASI AI (LAZY IMPORT)
# ==========================================

@st.cache_data(show_spinner=False)
def load_evaluation_bundle():
    if not DATA_PATH.exists():
        return None

    import joblib
    import pandas as pd
    from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
    from sklearn.model_selection import train_test_split

    df = pd.read_csv(DATA_PATH)
    counts = (
        df.groupby(["label", "hand"])
        .size()
        .unstack(fill_value=0)
        .reindex(GESTURES, fill_value=0)
    )

    dist = {
        "Left": [int(counts["Left"].get(g, 0)) if "Left" in counts.columns else 0 for g in GESTURES],
        "Right": [int(counts["Right"].get(g, 0)) if "Right" in counts.columns else 0 for g in GESTURES]
    }

    results = {}
    for hand in ("Left", "Right"):
        model_path = MODEL_DIR / f"knn_{hand.lower()}.joblib"
        if not model_path.exists():
            continue

        hand_df = df[df["hand"] == hand].copy()
        if hand_df.empty:
            continue

        X = hand_df[FEATURE_COLUMNS]
        y = hand_df["label"]

        _, X_test, _, y_test = train_test_split(
            X,
            y,
            test_size=0.2,
            random_state=42,
            stratify=y
        )

        model = joblib.load(model_path)
        y_pred = model.predict(X_test)

        acc = accuracy_score(y_test, y_pred)
        cm = confusion_matrix(y_test, y_pred, labels=GESTURES)
        report = classification_report(
            y_test,
            y_pred,
            labels=GESTURES,
            output_dict=True,
            zero_division=0
        )

        report_rows = []
        for g in GESTURES:
            row = report[g]
            report_rows.append([
                g,
                f"{row['precision']:.4f}",
                f"{row['recall']:.4f}",
                f"{row['f1-score']:.4f}",
                int(row["support"])
            ])

        results[hand] = {
            "accuracy": float(acc),
            "confusion_matrix": cm.tolist(),
            "report_rows": report_rows,
            "total_samples": int(len(hand_df)),
            "test_samples": int(len(X_test))
        }

    return {
        "total_samples": int(len(df)),
        "dist": dist,
        "hands": results
    }


def plot_confusion_matrix(cm_list, title):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np

    cm = np.array(cm_list)
    fig, ax = plt.subplots(figsize=(5.2, 4.4))
    im = ax.imshow(cm, interpolation="nearest", cmap="Blues")
    ax.figure.colorbar(im, ax=ax, fraction=0.046, pad=0.04)

    ax.set(
        xticks=np.arange(len(GESTURES)),
        yticks=np.arange(len(GESTURES)),
        xticklabels=GESTURES,
        yticklabels=GESTURES,
        title=title,
        ylabel="Actual Gesture",
        xlabel="Predicted Gesture"
    )
    plt.setp(ax.get_xticklabels(), rotation=30, ha="right", fontsize=8.5)
    plt.setp(ax.get_yticklabels(), fontsize=8.5)

    thresh = cm.max() / 2.0 if cm.max() > 0 else 0
    for i in range(cm.shape[0]):
        for j in range(cm.shape[1]):
            ax.text(
                j,
                i,
                format(cm[i, j], "d"),
                ha="center",
                va="center",
                color="white" if cm[i, j] > thresh else "#101C2C",
                fontsize=9,
                fontweight="bold"
            )

    fig.tight_layout()
    return fig


def plot_dataset_distribution(dist):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np

    x = np.arange(len(GESTURES))
    width = 0.36

    fig, ax = plt.subplots(figsize=(8.2, 3.6))
    bars1 = ax.bar(x - width / 2, dist["Left"], width, label="Left Hand", color="#174A78")
    bars2 = ax.bar(x + width / 2, dist["Right"], width, label="Right Hand", color="#4EA1D3")

    max_val = max(dist["Left"] + dist["Right"] + [10])
    ax.set_ylabel("Jumlah Sampel")
    ax.set_title("Distribusi Dataset Gestur (Tangan Kiri vs Kanan)", pad=22)
    ax.set_xticks(x)
    ax.set_xticklabels(GESTURES, fontsize=9)
    ax.set_ylim(0, max_val * 1.18)
    ax.legend(frameon=False, loc="lower center", bbox_to_anchor=(0.5, 1.01), ncol=2)
    ax.grid(axis="y", linestyle="--", alpha=0.35)

    for bars in (bars1, bars2):
        for bar in bars:
            h = bar.get_height()
            ax.annotate(
                f"{int(h)}",
                xy=(bar.get_x() + bar.get_width() / 2, h),
                xytext=(0, 3),
                textcoords="offset points",
                ha="center",
                va="bottom",
                fontsize=8
            )

    fig.tight_layout()
    return fig


# ==========================================
# 5. SIDEBAR NAVIGASI & STATUS SISTEM
# ==========================================

st.sidebar.title("🖐️ AirCommand Studio")
page = st.sidebar.radio(
    "Navigasi",
    [
        "🏠 Overview & Showcase",
        "🎬 Presentation Studio",
        "📈 AI Evaluation"
    ]
)

st.sidebar.divider()
st.sidebar.subheader("Status Komponen")

left_ok = (MODEL_DIR / "knn_left.joblib").exists()
right_ok = (MODEL_DIR / "knn_right.joblib").exists()
data_ok = DATA_PATH.exists()
running_ok = is_controller_running()

st.sidebar.write(f"{'✅' if left_ok else '❌'} Model KNN Left")
st.sidebar.write(f"{'✅' if right_ok else '❌'} Model KNN Right")
st.sidebar.write(f"{'✅' if data_ok else '❌'} Dataset Two-Hands")
st.sidebar.write(f"{'🟢' if running_ok else '⚪'} Controller: {'Aktif' if running_ok else 'Berhenti'}")


# ==========================================
# 6. HEADER DASHBOARD
# ==========================================

st.markdown("""
<div class="hero">
    <p>AI-POWERED DUAL-HAND GESTURE PRESENTATION SYSTEM</p>
    <h1>🖐️ AirCommand Studio</h1>
    <p>Present Smarter. Control Naturally.</p>
</div>
""", unsafe_allow_html=True)


# ==========================================
# HALAMAN 1: OVERVIEW & SHOWCASE
# ==========================================

if page == "🏠 Overview & Showcase":
    total_samples = count_dataset_samples()

    st.subheader("Project Overview")
    st.write(
        "AirCommand Studio adalah aplikasi Computer Vision berbasis dual-hand gesture "
        "yang memungkinkan pengguna mengontrol slide PowerPoint dengan tangan kiri "
        "serta menggerakkan pointer, mencoret, dan menghapus anotasi secara real-time "
        "dengan tangan kanan."
    )

    st.subheader("System Overview")
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.metric("Computer Vision", "MediaPipe Hands")
    with c2:
        st.metric("AI Algorithm", "KNN (k=5)")
    with c3:
        st.metric("Target Gestures", "5 Classes × 2 Hands")
    with c4:
        st.metric("Dataset Samples", f"{total_samples:,}")

    st.divider()
    st.subheader("How Our AI Works")
    st.caption("Alur pemrosesan gestur tangan dari webcam hingga aksi pada PowerPoint.")

    s1, s2, s3, s4, s5 = st.columns(5)
    with s1:
        with st.container(border=True):
            st.markdown("### 📷 Input")
            st.write("Webcam menangkap frame video real-time.")
    with s2:
        with st.container(border=True):
            st.markdown("### 🖐️ Tracking")
            st.write("MediaPipe mendeteksi 21 landmark per tangan.")
    with s3:
        with st.container(border=True):
            st.markdown("### 📊 Features")
            st.write("Normalisasi koordinat relatif ke pergelangan (63 fitur).")
    with s4:
        with st.container(border=True):
            st.markdown("### 🧠 AI Model")
            st.write("Model KNN terpisah mengklasifikasi tangan kiri & kanan.")
    with s5:
        with st.container(border=True):
            st.markdown("### ⚡ Action")
            st.write("Controller mengirim shortcut & sinyal mouse SendInput.")

    st.divider()
    st.subheader("Dual-Hand Gesture Command Map")

    col_left, col_right = st.columns(2)
    with col_left:
        with st.container(border=True):
            st.markdown("#### 🤚 Left Hand — Kontrol Presentasi")
            left_rows = [
                [g, cmd, COMMAND_DESCRIPTIONS.get(cmd, "-")]
                for g, cmd in LEFT_COMMANDS.items()
            ]
            render_table(["Gestur", "Command", "Fungsi"], left_rows)

    with col_right:
        with st.container(border=True):
            st.markdown("#### ✋ Right Hand — Pointer & Air Annotation")
            right_rows = [
                [g, cmd, COMMAND_DESCRIPTIONS.get(cmd, "-")]
                for g, cmd in RIGHT_COMMANDS.items()
            ]
            render_table(["Gestur", "Command", "Fungsi"], right_rows)


# ==========================================
# HALAMAN 2: PRESENTATION STUDIO
# ==========================================

elif page == "🎬 Presentation Studio":
    st.subheader("Presentation Studio — Live Dual-Hand Controller")
    st.write(
        "Jalankan kontrol presentasi gestur langsung dari sini. Pastikan file PowerPoint "
        "sudah terbuka sebelum mengaktifkan controller."
    )

    ppt_windows, slideshow_windows = check_powerpoint_status()

    col_status, col_refresh = st.columns([5, 1])
    with col_status:
        ppt_badge = (
            f'<span class="status-badge badge-ok">PowerPoint Terdeteksi ({len(ppt_windows)})</span>'
            if ppt_windows else
            '<span class="status-badge badge-warn">PowerPoint Belum Terbuka</span>'
        )
        ss_badge = (
            '<span class="status-badge badge-ok">Slide Show Aktif</span>'
            if slideshow_windows else
            '<span class="status-badge badge-warn">Slide Show Belum Aktif (Gunakan THUMBS_UP kiri / F5)</span>'
        )
        st.markdown(ppt_badge + ss_badge, unsafe_allow_html=True)

    with col_refresh:
        if st.button("🔄 Refresh", use_container_width=True):
            st.rerun()

    st.divider()

    col_ctrl, col_ppt = st.columns([1.2, 1])

    with col_ctrl:
        with st.container(border=True):
            st.markdown("### ⚙️ Pengaturan & Kontrol")

            camera_idx = st.number_input(
                "Camera Index",
                min_value=0,
                max_value=5,
                value=0,
                step=1,
                help="Biasanya 0 untuk webcam bawaan laptop."
            )
            smoothing = st.slider(
                "Pointer Smoothing (lebih tinggi = lebih cepat & responsif)",
                min_value=0.40,
                max_value=0.95,
                value=0.78,
                step=0.02
            )
            stable_frames = st.slider(
                "Stable Frames (jumlah frame stabil sebelum perintah jalan)",
                min_value=1,
                max_value=8,
                value=3,
                step=1
            )
            margin = st.slider(
                "Active Area Margin (jarak pinggir kamera agar sudut slide mudah dijangkau)",
                min_value=0.00,
                max_value=0.20,
                value=0.08,
                step=0.01
            )

            running = is_controller_running()
            btn_col1, btn_col2 = st.columns(2)

            with btn_col1:
                if st.button(
                    "▶️ Start Gesture Controller",
                    type="primary",
                    disabled=running or not (left_ok and right_ok),
                    use_container_width=True
                ):
                    start_controller(camera_idx, smoothing, stable_frames, margin)
                    st.rerun()

            with btn_col2:
                if st.button(
                    "⏹️ Stop Controller",
                    disabled=not running,
                    use_container_width=True
                ):
                    stop_controller()
                    st.rerun()

            if running:
                st.success(
                    "Controller sedang berjalan! Jendela webcam OpenCV akan muncul. "
                    "Tekan tombol Stop di sini atau tekan tombol Q pada jendela webcam untuk berhenti."
                )
            elif not (left_ok and right_ok):
                st.error("Model KNN belum ditemukan di folder models/. Jalankan training terlebih dahulu.")
            else:
                st.info("Klik Start Gesture Controller untuk mulai mengontrol PowerPoint.")

    with col_ppt:
        with st.container(border=True):
            st.markdown("### 📂 File Presentasi (Opsional)")
            uploaded_pptx = st.file_uploader(
                "Simpan file PowerPoint ke folder slides/",
                type=["pptx", "ppt"]
            )
            if uploaded_pptx is not None:
                save_path = SLIDES_DIR / uploaded_pptx.name
                save_path.write_bytes(uploaded_pptx.getbuffer())
                st.success(f"Tersimpan di slides/{uploaded_pptx.name}")

            pptx_files = sorted(
                list(SLIDES_DIR.glob("*.pptx")) + list(SLIDES_DIR.glob("*.ppt"))
            )
            if pptx_files:
                selected_slide = st.selectbox(
                    "Pilih file di folder slides/",
                    options=pptx_files,
                    format_func=lambda p: p.name
                )
                if st.button("🚀 Buka di PowerPoint", use_container_width=True):
                    os.startfile(str(selected_slide))
                    st.toast(f"Membuka {selected_slide.name} di PowerPoint...")
            else:
                st.caption(
                    "Folder slides/ masih kosong. Kamu bisa upload file .pptx di atas "
                    "atau langsung buka file PowerPoint milikmu seperti biasa."
                )

    st.divider()
    with st.expander("📋 Panduan Cepat Gestur Saat Presentasi", expanded=True):
        g1, g2 = st.columns(2)
        with g1:
            st.markdown("**Tangan Kiri (Slide)**")
            for g, cmd in LEFT_COMMANDS.items():
                st.write(f"- `{g}` → **{cmd}** ({COMMAND_DESCRIPTIONS.get(cmd, '')})")
        with g2:
            st.markdown("**Tangan Kanan (Pointer & Coret)**")
            for g, cmd in RIGHT_COMMANDS.items():
                st.write(f"- `{g}` → **{cmd}** ({COMMAND_DESCRIPTIONS.get(cmd, '')})")


# ==========================================
# HALAMAN 3: AI EVALUATION
# ==========================================

elif page == "📈 AI Evaluation":
    st.subheader("AI Model Evaluation — Dual-Hand KNN")
    st.caption(
        "Evaluasi dilakukan pada 20% data uji (train_test_split stratify, random_state=42) "
        "sesuai konfigurasi training di modules/train_knn.py."
    )

    with st.spinner("Memuat library & evaluasi model AI..."):
        bundle = load_evaluation_bundle()

    if not bundle or not bundle["hands"]:
        st.warning("Dataset atau model KNN belum lengkap. Pastikan data/gestures_two_hands.csv dan models/knn_*.joblib tersedia.")
    else:
        import matplotlib.pyplot as plt

        left_res = bundle["hands"].get("Left")
        right_res = bundle["hands"].get("Right")

        m1, m2, m3, m4 = st.columns(4)
        with m1:
            st.metric("Total Dataset", f"{bundle['total_samples']:,} sampel")
        with m2:
            st.metric(
                "Akurasi Left Hand",
                f"{left_res['accuracy'] * 100:.2f}%" if left_res else "-"
            )
        with m3:
            st.metric(
                "Akurasi Right Hand",
                f"{right_res['accuracy'] * 100:.2f}%" if right_res else "-"
            )
        with m4:
            st.metric("Jumlah Fitur", "63 (21 landmark × XYZ)")

        st.divider()
        st.subheader("Distribusi Dataset")
        dist_fig = plot_dataset_distribution(bundle["dist"])
        st.pyplot(dist_fig, use_container_width=False)
        plt.close(dist_fig)

        st.divider()
        st.subheader("Confusion Matrix")
        cm_col1, cm_col2 = st.columns(2)

        with cm_col1:
            if left_res:
                fig_l = plot_confusion_matrix(
                    left_res["confusion_matrix"],
                    f"Left Hand (Test: {left_res['test_samples']} sampel)"
                )
                st.pyplot(fig_l, use_container_width=True)
                plt.close(fig_l)

        with cm_col2:
            if right_res:
                fig_r = plot_confusion_matrix(
                    right_res["confusion_matrix"],
                    f"Right Hand (Test: {right_res['test_samples']} sampel)"
                )
                st.pyplot(fig_r, use_container_width=True)
                plt.close(fig_r)

        st.divider()
        st.subheader("Classification Report per Gestur")
        rep_col1, rep_col2 = st.columns(2)
        rep_headers = ["Gesture", "Precision", "Recall", "F1-Score", "Support"]

        with rep_col1:
            if left_res:
                st.markdown("#### 🤚 Left Hand")
                render_table(rep_headers, left_res["report_rows"])

        with rep_col2:
            if right_res:
                st.markdown("#### ✋ Right Hand")
                render_table(rep_headers, right_res["report_rows"])

    st.divider()
    with st.expander("🛠️ Model Maintenance — Latih Ulang Model KNN"):
        st.write(
            "Gunakan tombol ini hanya jika kamu baru menambah/mengubah data di "
            "`data/gestures_two_hands.csv`."
        )
        if st.button("🔁 Latih Ulang Model KNN Sekarang"):
            with st.spinner("Sedang melatih ulang model KNN..."):
                result = subprocess.run(
                    [sys.executable, str(TRAIN_SCRIPT)],
                    cwd=str(BASE_DIR),
                    capture_output=True,
                    text=True
                )
            if result.returncode == 0:
                st.cache_data.clear()
                st.success("Training selesai! Metrik evaluasi diperbarui.")
                st.code(result.stdout)
            else:
                st.error("Training gagal:")
                st.code(result.stderr or result.stdout)


# ==========================================
# 7. FOOTER
# ==========================================

st.divider()
st.caption("AIRCOMMAND STUDIO | Computer Vision UAS Project")
st.caption("Developed with Python, OpenCV, MediaPipe, Scikit-learn, and Streamlit.")