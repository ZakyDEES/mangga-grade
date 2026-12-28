"""Logika feature engineering dan prediksi grade mangga Harumanis.

Diekstrak dari notebook FINAL_MODEL_AI_CEK_KUALITAS_MANGGA.ipynb (Bagian 3 & 9)
agar dapat dipakai langsung oleh backend FastAPI.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd

FITUR_DASAR = ["Weight", "Length", "Circumference"]
FITUR_TAMBAHAN = ["Volume", "Density", "Rasio_L_C"]
FITUR = FITUR_DASAR + FITUR_TAMBAHAN
GRADE_ORDER = ["A", "B", "C"]
TOLERANSI_RENTANG = 0.10

LABEL_FITUR = {
    "Weight": ("Berat", "g"),
    "Length": ("Panjang", "cm"),
    "Circumference": ("Lingkar", "cm"),
}

DEFAULT_MODEL_PATH = Path(__file__).resolve().parent / "model" / "model_grading_harumanis.joblib"


def tambah_fitur(data: pd.DataFrame | np.ndarray) -> pd.DataFrame:
    """Ubah input 3 kolom (Weight, Length, Circumference) menjadi 6 fitur model."""
    d = pd.DataFrame(np.asarray(data, dtype=float), columns=FITUR_DASAR)
    d["Volume"] = d["Length"] * d["Circumference"] ** 2
    d["Density"] = d["Weight"] / d["Volume"]
    d["Rasio_L_C"] = d["Length"] / d["Circumference"]
    return d[FITUR]


def muat_paket_model(path: Path | str = DEFAULT_MODEL_PATH) -> dict[str, Any]:
    """Muat paket model .joblib sekali saat server mulai."""
    model_path = Path(path)
    if not model_path.exists():
        raise FileNotFoundError(
            f"File model tidak ditemukan di: {model_path}. "
            "Pastikan model_grading_harumanis.joblib sudah disalin ke folder backend/model/."
        )
    paket = joblib.load(model_path)
    if not isinstance(paket, dict) or "model" not in paket:
        raise ValueError("Format paket .joblib tidak sesuai (key 'model' tidak ditemukan).")
    return paket


def _ditolak(pesan: list[str], input_nilai: dict[str, float] | None = None) -> dict[str, Any]:
    return {
        "status": "ditolak",
        "grade": None,
        "probabilitas": {},
        "keyakinan": None,
        "tingkat_keyakinan": None,
        "alternatif": None,
        "fitur_turunan": {},
        "input": input_nilai or {},
        "peringatan": pesan,
    }


def prediksi_grade(
    paket: dict[str, Any],
    berat: Any,
    panjang: Any,
    lingkar: Any,
) -> dict[str, Any]:
    """Prediksi grade satu buah mangga dari 3 ukuran fisik mentah.

    Mengembalikan dict dengan status: 'ok', 'peringatan', atau 'ditolak'.
    """
    # 1. Validasi tipe & nilai angka
    if berat is None or panjang is None or lingkar is None:
        return _ditolak(["Berat, panjang, dan lingkar wajib diisi semua."])

    if any(isinstance(v, bool) for v in (berat, panjang, lingkar)):
        return _ditolak(["Berat, panjang, dan lingkar harus berupa angka."])

    try:
        nilai = {
            "Weight": float(berat),
            "Length": float(panjang),
            "Circumference": float(lingkar),
        }
    except (TypeError, ValueError):
        return _ditolak(["Berat, panjang, dan lingkar harus berupa angka."])

    if not all(np.isfinite(v) for v in nilai.values()):
        return _ditolak(["Nilai tidak boleh NaN atau tak hingga."], nilai)

    # 2. Tolak input mustahil (di luar batas fisik buah)
    tidak_wajar: list[str] = []
    for f, v in nilai.items():
        nama, satuan = LABEL_FITUR[f]
        lo, hi = paket["batas_fisik"][f]
        if v <= 0:
            tidak_wajar.append(f"{nama} ({v:g} {satuan}) harus lebih besar dari 0.")
        elif not (lo <= v <= hi):
            tidak_wajar.append(
                f"{nama} ({v:g} {satuan}) di luar batas wajar buah ({lo:g}–{hi:g} {satuan})."
            )
    if tidak_wajar:
        return _ditolak(tidak_wajar, nilai)

    # 3. Cek rentang data latih (toleransi 10% dari lebar rentang)
    peringatan: list[str] = []
    for f, v in nilai.items():
        nama, satuan = LABEL_FITUR[f]
        lo, hi = paket["rentang"][f]
        lebar = hi - lo
        if not (lo - TOLERANSI_RENTANG * lebar <= v <= hi + TOLERANSI_RENTANG * lebar):
            peringatan.append(
                f"{nama} ({v:g} {satuan}) jauh di luar rentang data latih "
                f"({lo:.1f}–{hi:.1f} {satuan}); hasil prediksi kurang dapat dipercaya."
            )

    # 4. Hitung fitur turunan & prediksi probabilitas
    df_dasar = pd.DataFrame([nilai])[FITUR_DASAR]
    x_lengkap = tambah_fitur(df_dasar)
    x_model = x_lengkap[paket["fitur"]]

    model = paket["model"]
    proba = model.predict_proba(x_model)[0]
    raw_dist = {str(k): float(p) for k, p in zip(model.classes_, proba)}

    # Urutkan probabilitas tampilan konsisten A, B, C (jika tersedia)
    distribusi = {g: raw_dist[g] for g in GRADE_ORDER if g in raw_dist}
    for k, v in raw_dist.items():
        if k not in distribusi:
            distribusi[k] = v

    urut = sorted(raw_dist.items(), key=lambda kv: kv[1], reverse=True)
    grade, keyakinan = urut[0]
    alternatif = urut[1][0] if len(urut) > 1 else None

    # 5. Kategori keyakinan
    if keyakinan >= 0.80:
        tingkat = "tinggi"
    elif keyakinan >= 0.60:
        tingkat = "sedang"
    else:
        tingkat = "rendah"
        if alternatif:
            peringatan.append(
                f"Keyakinan rendah ({keyakinan:.0%}); grade {grade} dan {alternatif} "
                "hampir sama mungkin."
            )
        else:
            peringatan.append(f"Keyakinan rendah ({keyakinan:.0%}).")

    turunan = x_lengkap.iloc[0]

    return {
        "status": "peringatan" if peringatan else "ok",
        "grade": grade,
        "probabilitas": {k: round(v, 4) for k, v in distribusi.items()},
        "keyakinan": round(keyakinan, 4),
        "tingkat_keyakinan": tingkat,
        "alternatif": alternatif,
        "fitur_turunan": {f: round(float(turunan[f]), 4) for f in FITUR_TAMBAHAN},
        "input": nilai,
        "peringatan": peringatan,
    }


def ringkasan_model(paket: dict[str, Any]) -> dict[str, Any]:
    """Ringkasan metadata model untuk footer info & endpoint /api/model-info."""
    return {
        "nama_model": paket.get("nama_model"),
        "parameter": paket.get("parameter", {}),
        "kelas": [str(k) for k in paket.get("kelas", GRADE_ORDER)],
        "fitur_dasar": list(paket.get("fitur_dasar", FITUR_DASAR)),
        "fitur_turunan": list(paket.get("fitur_turunan", FITUR_TAMBAHAN)),
        "rumus_fitur": paket.get("rumus_fitur", {}),
        "rentang": {
            k: [round(float(v[0]), 2), round(float(v[1]), 2)]
            for k, v in paket.get("rentang", {}).items()
        },
        "batas_fisik": {
            k: [float(v[0]), float(v[1])]
            for k, v in paket.get("batas_fisik", {}).items()
        },
        "metrik": paket.get("metrik", {}),
        "versi_sklearn": paket.get("versi_sklearn"),
        "tanggal_latih": paket.get("tanggal_latih"),
        "sumber_dataset": "Harumanis Mango Physical Measurement (Kaggle - mohdnazuan)",
    }
