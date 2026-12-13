
import pandas as pd
import numpy as np
import joblib

from pathlib import Path

from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.neighbors import KNeighborsClassifier
from sklearn.metrics import accuracy_score, classification_report

# ==========================================
# 1. PENGATURAN PATH
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent

CSV_PATH = BASE_DIR / "data" / "gestures_two_hands.csv"
MODEL_FOLDER = BASE_DIR / "models"

MODEL_FOLDER.mkdir(parents=True, exist_ok=True)

GESTURES = [
    "OPEN_PALM",
    "FIST",
    "THUMBS_UP",
    "V_SIGN",
    "POINTING"
]

HANDS = ["Left", "Right"]

FEATURE_COLUMNS = [
    f"feature_{i}" for i in range(63)
]

# ==========================================
# 2. MEMUAT DATASET
# ==========================================

print("=" * 50)
print("AIRCOMMAND STUDIO - KNN TRAINING")
print("=" * 50)

if not CSV_PATH.exists():
    raise FileNotFoundError(
        f"Dataset tidak ditemukan: {CSV_PATH}"
    )

df = pd.read_csv(CSV_PATH)

print("\nDataset berhasil dimuat!")
print("Total sampel:", len(df))

# Memeriksa struktur dataset

required_columns = (
    ["hand", "label"] + FEATURE_COLUMNS
)

missing_columns = [
    col for col in required_columns
    if col not in df.columns
]

if missing_columns:
    raise ValueError(
        f"Kolom dataset tidak lengkap: {missing_columns}"
    )

# Memastikan fitur berupa angka

df[FEATURE_COLUMNS] = df[FEATURE_COLUMNS].apply(
    pd.to_numeric,
    errors="coerce"
)

if df[FEATURE_COLUMNS].isnull().any().any():
    raise ValueError(
        "Dataset memiliki nilai kosong atau bukan angka!"
    )

if not np.isfinite(
    df[FEATURE_COLUMNS].to_numpy()
).all():
    raise ValueError(
        "Dataset memiliki nilai tidak valid!"
    )

# ==========================================
# 3. TRAINING MODEL KNN
# ==========================================

for hand in HANDS:

    print("\n" + "=" * 50)
    print(f"TRAINING MODEL: {hand.upper()} HAND")
    print("=" * 50)

    # Mengambil dataset berdasarkan tangan

    hand_df = df[
        df["hand"] == hand
    ].copy()

    if hand_df.empty:
        raise ValueError(
            f"Dataset untuk tangan {hand} kosong!"
        )

    X = hand_df[FEATURE_COLUMNS]
    y = hand_df["label"]

    # Memeriksa jumlah kelas

    print("\nJumlah sampel setiap gestur:")

    print(y.value_counts())

    if set(y.unique()) != set(GESTURES):
        raise ValueError(
            f"Gestur untuk {hand} tidak lengkap!"
        )

    if (y.value_counts() < 2).any():
        raise ValueError(
            "Setiap kelas membutuhkan minimal 2 sampel!"
        )

    # Membagi data training dan testing

    X_train, X_test, y_train, y_test = (
        train_test_split(
            X,
            y,
            test_size=0.2,
            random_state=42,
            stratify=y
        )
    )

    print("\nJumlah data training:", len(X_train))
    print("Jumlah data testing:", len(X_test))

    # Membuat pipeline KNN

    model = Pipeline([
        (
            "scaler",
            StandardScaler()
        ),
        (
            "knn",
            KNeighborsClassifier(
                n_neighbors=5,
                weights="distance",
                metric="euclidean"
            )
        )
    ])

    # Melatih model

    print("\nSedang melatih model...")

    model.fit(X_train, y_train)

    # Menguji model

    predictions = model.predict(X_test)

    accuracy = accuracy_score(
        y_test,
        predictions
    )

    print("\nHASIL EVALUASI")
    print("-" * 40)

    print(
        f"Accuracy {hand}: {accuracy * 100:.2f}%"
    )

    print("\nClassification Report:")

    print(
        classification_report(
            y_test,
            predictions,
            labels=GESTURES,
            zero_division=0
        )
    )

    # Menyimpan model

    model_path = (
        MODEL_FOLDER / f"knn_{hand.lower()}.joblib"
    )

    joblib.dump(
        model,
        model_path
    )

    print("Model berhasil disimpan:")
    print(model_path)

# ==========================================
# 4. TRAINING SELESAI
# ==========================================

print("\n" + "=" * 50)
print("AIRCOMMAND STUDIO")
print("DUAL HAND KNN TRAINING COMPLETED!")
print("=" * 50)

print("\nModel yang berhasil dibuat:")
print("- knn_left.joblib")
print("- knn_right.joblib")

print("\nLokasi model:", MODEL_FOLDER)
