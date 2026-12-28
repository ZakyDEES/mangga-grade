# Harumanis Check — Web App Penentuan Grade Mangga

Aplikasi web berbasis **FastAPI + HTML/CSS/JS** untuk menentukan kualitas (**Grade A / B / C**) mangga Harumanis berdasarkan tiga ukuran fisik buah:
- **Berat** (gram)
- **Panjang** (cm)
- **Lingkar** (cm)

Model yang digunakan adalah file `model_grading_harumanis.joblib` (hasil pelatihan 6 algoritma machine learning pada dataset Kaggle *Harumanis Mango Physical Measurement* oleh `mohdnazuan`).

---

## Struktur Folder

```text
mangga-grade-app/
├── backend/
│   ├── main.py              # Server FastAPI (API & penyaji halaman web)
│   ├── inference.py         # Feature engineering & logika prediksi (dari notebook)
│   └── model/
│       └── model_grading_harumanis.joblib
├── frontend/
│   ├── index.html           # Halaman utama (form + hasil prediksi)
│   ├── style.css            # Desain responsif desktop & HP
│   └── app.js               # Interaksi form ke API FastAPI
├── requirements.txt         # Daftar paket Python (scikit-learn==1.6.1)
├── run.bat                  # Klik 2x untuk menjalankan di Windows
└── README.md
```

---

## Cara Menjalankan di Laptop (Windows)

### Cara Paling Mudah
1. Klik 2x file **`run.bat`**.
2. Browser akan otomatis terbuka ke **`http://127.0.0.1:8000`**.
3. Untuk menghentikan server, tekan `Ctrl + C` di jendela terminal (atau tutup jendelanya).

### Cara Manual (Terminal / PowerShell)
```powershell
# 1. Buat virtual environment (sekali saja)
py -3.12 -m venv .venv

# 2. Pasang dependensi (sekali saja)
.venv\Scripts\python.exe -m pip install -r requirements.txt

# 3. Jalankan server
.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```

Setelah server aktif:
- **Tampilan Website:** http://127.0.0.1:8000
- **Dokumentasi API (Swagger UI):** http://127.0.0.1:8000/docs

---

## Endpoint API

| Method | Endpoint | Fungsi |
|---|---|---|
| `GET` | `/api/health` | Cek status server & apakah model sudah termuat |
| `GET` | `/api/model-info` | Info algoritma aktif, jumlah data, metrik, batas fisik |
| `POST` | `/api/predict` | Prediksi grade dari JSON `{ "berat", "panjang", "lingkar" }` |

Contoh body `POST /api/predict`:
```json
{
  "berat": 486.5,
  "panjang": 14.0,
  "lingkar": 27.0
}
```

---

## Cara Online-kan Gratis ke Internet (Opsional — Render)

Jika nanti butuh link publik (misalnya `https://harumanis-check.onrender.com`) agar dosen bisa mencoba dari HP:

1. Upload isi folder `mangga-grade-app/` ini ke sebuah repository **GitHub** (jangan upload folder `.venv/`).
2. Buat akun gratis di [render.com](https://render.com) dan masuk dengan GitHub.
3. Klik **New + → Web Service**, lalu pilih repository tersebut.
4. Isi pengaturan berikut:
   - **Runtime:** `Python 3`
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `uvicorn backend.main:app --host 0.0.0.0 --port $PORT`
   - **Instance Type:** `Free`
5. Klik **Create Web Service** dan tunggu beberapa menit sampai status berubah menjadi **Live**.

> **Catatan Demo:** Di paket gratis Render, server akan "tidur" jika lama tidak diakses. Saat akan presentasi, buka link website 1–2 menit sebelumnya agar server sudah aktif.

---

## Catatan Model
- `scikit-learn` dikunci di versi **`1.6.1`** sesuai versi saat file `.joblib` dilatih.
- Aplikasi ini adalah **alat bantu grading berbasis ukuran fisik**, bukan pengganti uji rasa atau tingkat kematangan akhir buah.
