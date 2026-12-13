
import streamlit as st

# ==========================================
# 1. KONFIGURASI HALAMAN
# ==========================================

st.set_page_config(
    page_title="AirCommand Studio",
    page_icon="🖐️",
    layout="wide"
)

# ==========================================
# 2. DESAIN APLIKASI
# ==========================================

st.markdown("""
<style>
    .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
    }

    .hero {
        background: linear-gradient(120deg, #101C2C, #174A78);
        padding: 35px;
        border-radius: 18px;
        color: white;
        margin-bottom: 25px;
    }

    .hero h1 {
        color: white;
        font-size: 42px;
        margin-bottom: 5px;
    }

    .hero p {
        color: #C7DFF5;
        font-size: 17px;
    }
</style>
""", unsafe_allow_html=True)

# ==========================================
# 3. HEADER DASHBOARD
# ==========================================

st.markdown("""
<div class="hero">
    <p>AI-POWERED GESTURE PRESENTATION SYSTEM</p>
    <h1>🖐️ AirCommand Studio</h1>
    <p>Present Smarter. Control Naturally.</p>
</div>
""", unsafe_allow_html=True)

# ==========================================
# 4. INFORMASI PROJECT
# ==========================================

st.subheader("Project Overview")

st.write(
    "AirCommand Studio adalah aplikasi Computer Vision "
    "yang memungkinkan pengguna mengontrol presentasi "
    "dan melakukan anotasi menggunakan gerakan tangan."
)

# ==========================================
# 5. STATUS KOMPONEN
# ==========================================

st.subheader("System Overview")

col1, col2, col3 = st.columns(3)

with col1:
    st.metric("Computer Vision", "MediaPipe")

with col2:
    st.metric("AI Algorithm", "KNN")

with col3:
    st.metric("Target Gestures", "5 Classes")

# ==========================================
# 6. VISUALISASI ALUR KERJA AI
# ==========================================

st.divider()

st.subheader("How Our AI Works")

st.caption(
    "Alur proses pengenalan gestur tangan dalam AirCommand Studio."
)

step1, step2, step3, step4, step5 = st.columns(5)

with step1:
    with st.container(border=True):
        st.markdown("### 📷 Input")
        st.write("Webcam menangkap gambar tangan.")

with step2:
    with st.container(border=True):
        st.markdown("### 🖐️ Tracking")
        st.write("MediaPipe mendeteksi landmark tangan.")

with step3:
    with st.container(border=True):
        st.markdown("### 📊 Features")
        st.write("Sistem mengekstraksi fitur gestur.")

with step4:
    with st.container(border=True):
        st.markdown("### 🧠 AI Model")
        st.write("KNN mengklasifikasikan gestur.")

with step5:
    with st.container(border=True):
        st.markdown("### ⚡ Action")
        st.write("Aplikasi menjalankan perintah.")

# ==========================================
# 7. MODUL APLIKASI
# ==========================================

st.divider()

st.subheader("Application Modules")

col1, col2, col3 = st.columns(3)

with col1:
    with st.container(border=True):
        st.markdown("### 🎞️ Presentation Studio")
        st.write("Menampilkan slide presentasi interaktif.")

with col2:
    with st.container(border=True):
        st.markdown("### 🖐️ Gesture Recognition")
        st.write("Mengenali gerakan tangan secara real-time.")

with col3:
    with st.container(border=True):
        st.markdown("### ✍️ Air Annotation")
        st.write("Menggambar dan menunjuk menggunakan jari.")

col4, col5 = st.columns(2)

with col4:
    with st.container(border=True):
        st.markdown("### 🌐 Project Showcase")
        st.write("Menampilkan diagram, arsitektur, dan visualisasi AI.")

with col5:
    with st.container(border=True):
        st.markdown("### 📈 AI Evaluation")
        st.write("Menampilkan hasil pengujian dan evaluasi model.")

# ==========================================
# 8. FOOTER
# ==========================================

st.divider()

st.caption(
    "AIRCOMMAND STUDIO | Computer Vision UAS Project"
)

st.caption(
    "Developed with Python, OpenCV, MediaPipe, "
    "Scikit-learn, and Streamlit."
)
