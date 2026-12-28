"""Ekspor hasil prediksi model_grading_harumanis.joblib ke file Excel (.xlsx) per grade."""

from __future__ import annotations

from pathlib import Path

import openpyxl
import pandas as pd
from openpyxl.chart import BarChart, Reference
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from backend.inference import DEFAULT_MODEL_PATH, muat_paket_model, prediksi_grade

CSV_PATH = Path(r"D:\Dokumen\TUBES KELOMPOK AI\mangga harumanis dataset.csv")
OUTPUT_PATH = Path(r"D:\Dokumen\TUBES KELOMPOK AI\Hasil_Prediksi_Grade_Mangga_Harumanis.xlsx")

# Palet warna seragam dengan web Harumanis Check
COLOR_DARK = "1C271B"
COLOR_PRIMARY = "2E7D32"
COLOR_HEADER_TEXT = "FFFFFF"
COLOR_SUBTITLE_BG = "EDF7ED"
COLOR_NOTE_BG = "FFF7E6"
COLOR_NOTE_TEXT = "7A4B00"
COLOR_BORDER = "D5DFD1"
COLOR_ALT_ROW = "F7FAF5"

GRADE_STYLE = {
    "A": {"bg": "EDF7ED", "fg": "1B5E20", "tab": "2E7D32", "head": "2E7D32"},
    "B": {"bg": "FFF8E1", "fg": "8A5300", "tab": "F0A500", "head": "C88700"},
    "C": {"bg": "FEF1F1", "fg": "9E1F1F", "tab": "C62828", "head": "C62828"},
}

THIN_SIDE = Side(style="thin", color=COLOR_BORDER)
MED_GREEN = Side(style="medium", color=COLOR_PRIMARY)
CELL_BORDER = Border(left=THIN_SIDE, right=THIN_SIDE, top=THIN_SIDE, bottom=THIN_SIDE)
FONT_NAME = "Calibri"


def style_header_row(ws, row: int, start_col: int, end_col: int, fill_hex: str) -> None:
    fill = PatternFill("solid", fgColor=fill_hex)
    font = Font(name=FONT_NAME, size=10, bold=True, color=COLOR_HEADER_TEXT)
    align = Alignment(horizontal="center", vertical="center", wrap_text=True)
    for col in range(start_col, end_col + 1):
        c = ws.cell(row=row, column=col)
        c.fill = fill
        c.font = font
        c.alignment = align
        c.border = CELL_BORDER
    ws.row_dimensions[row].height = 28


def auto_fit_columns(ws, min_width: float = 9.0, max_width: float = 42.0, overrides: dict[int, float] | None = None) -> None:
    overrides = overrides or {}
    for col_idx in range(1, ws.max_column + 1):
        if col_idx in overrides:
            ws.column_dimensions[get_column_letter(col_idx)].width = overrides[col_idx]
            continue
        best = min_width
        for row_idx in range(1, ws.max_row + 1):
            val = ws.cell(row=row_idx, column=col_idx).value
            if val is None or (isinstance(val, str) and val.startswith("=")):
                continue
            text = str(val)
            if "\n" in text:
                length = max(len(part) for part in text.splitlines())
            else:
                length = len(text)
            best = max(best, length + 2.5)
        ws.column_dimensions[get_column_letter(col_idx)].width = min(best, max_width)


def build_data_rows(paket: dict, df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for idx, row in df.iterrows():
        no_val = int(row["No"]) if "No" in df.columns and pd.notna(row["No"]) else idx + 1
        hasil = prediksi_grade(paket, row["Weight"], row["Length"], row["Circumference"])
        turunan = hasil.get("fitur_turunan", {})
        proba = hasil.get("probabilitas", {})
        rows.append(
            {
                "No": no_val,
                "Weight": float(row["Weight"]),
                "Length": float(row["Length"]),
                "Circumference": float(row["Circumference"]),
                "Volume": float(turunan.get("Volume", 0.0)),
                "Density": float(turunan.get("Density", 0.0)),
                "Rasio_L_C": float(turunan.get("Rasio_L_C", 0.0)),
                "Grade_Asli": str(row["Grade"]).strip().upper(),
                "Prediksi": hasil.get("grade") or "-",
                "Prob_A": float(proba.get("A", 0.0)),
                "Prob_B": float(proba.get("B", 0.0)),
                "Prob_C": float(proba.get("C", 0.0)),
                "Keyakinan": float(hasil.get("keyakinan") or 0.0),
                "Tingkat_Keyakinan": (hasil.get("tingkat_keyakinan") or "-").capitalize(),
                "Alternatif": hasil.get("alternatif") or "-",
                "Status": hasil.get("status") or "-",
                "Peringatan": "; ".join(hasil.get("peringatan", [])),
            }
        )
    return pd.DataFrame(rows)


DATA_HEADERS = [
    "No",
    "Berat (g)",
    "Panjang (cm)",
    "Lingkar (cm)",
    "Volume (cm³)",
    "Density (g/cm³)",
    "Rasio L/C",
    "Grade Asli",
    "Prediksi Model",
    "Cocok?",
    "Prob. A",
    "Prob. B",
    "Prob. C",
    "Keyakinan",
    "Tingkat Keyakinan",
    "Alternatif",
    "Status",
    "Catatan / Peringatan",
]


def write_data_sheet(wb: openpyxl.Workbook, title: str, subtitle: str, data: pd.DataFrame, header_hex: str, tab_hex: str) -> tuple[int, int]:
    ws = wb.create_sheet(title=title)
    ws.sheet_properties.tabColor = tab_hex
    ws.views.sheetView[0].showGridLines = True

    last_col = len(DATA_HEADERS)
    # Title banner
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=last_col)
    t_cell = ws.cell(row=1, column=1, value=title if title == "Semua Data" else f"Hasil Prediksi Model — {title}")
    t_cell.font = Font(name=FONT_NAME, size=14, bold=True, color=COLOR_HEADER_TEXT)
    t_cell.fill = PatternFill("solid", fgColor=header_hex)
    t_cell.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[1].height = 30

    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=last_col)
    s_cell = ws.cell(row=2, column=1, value=subtitle)
    s_cell.font = Font(name=FONT_NAME, size=9.5, italic=True, color="3B4A39")
    s_cell.fill = PatternFill("solid", fgColor=COLOR_SUBTITLE_BG)
    s_cell.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[2].height = 20

    # Header row at row 3
    header_row = 3
    for col_idx, name in enumerate(DATA_HEADERS, start=1):
        ws.cell(row=header_row, column=col_idx, value=name)
    style_header_row(ws, header_row, 1, last_col, header_hex)

    start_row = 4
    for offset, rec in enumerate(data.to_dict(orient="records")):
        r = start_row + offset
        alt_fill = PatternFill("solid", fgColor=COLOR_ALT_ROW) if offset % 2 == 1 else PatternFill("solid", fgColor="FFFFFF")

        values = [
            rec["No"],
            rec["Weight"],
            rec["Length"],
            rec["Circumference"],
            rec["Volume"],
            rec["Density"],
            rec["Rasio_L_C"],
            rec["Grade_Asli"],
            rec["Prediksi"],
            f'=IF(H{r}=I{r},"Ya","Tidak")',
            rec["Prob_A"],
            rec["Prob_B"],
            rec["Prob_C"],
            rec["Keyakinan"],
            rec["Tingkat_Keyakinan"],
            rec["Alternatif"],
            rec["Status"],
            rec["Peringatan"] if rec["Peringatan"] else "-",
        ]

        for col_idx, val in enumerate(values, start=1):
            c = ws.cell(row=r, column=col_idx, value=val)
            c.font = Font(name=FONT_NAME, size=10, color=COLOR_DARK)
            c.border = CELL_BORDER
            c.fill = alt_fill
            c.alignment = Alignment(horizontal="center", vertical="center")

        # Number formats
        ws.cell(r, 1).number_format = "0"
        ws.cell(r, 2).number_format = "0.0"
        ws.cell(r, 3).number_format = "0.0"
        ws.cell(r, 4).number_format = "0.0"
        ws.cell(r, 5).number_format = "#,##0.0"
        ws.cell(r, 6).number_format = "0.0000"
        ws.cell(r, 7).number_format = "0.000"
        for pcol in (11, 12, 13, 14):
            ws.cell(r, pcol).number_format = "0.0%"
        ws.cell(r, 18).alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)

        # Highlight Prediksi & Grade Asli badges
        for gcol in (8, 9):
            gval = ws.cell(r, gcol).value
            if gval in GRADE_STYLE:
                st = GRADE_STYLE[gval]
                cell = ws.cell(r, gcol)
                cell.fill = PatternFill("solid", fgColor=st["bg"])
                cell.font = Font(name=FONT_NAME, size=10, bold=True, color=st["fg"])

        # Highlight mismatch
        cocok = rec["Grade_Asli"] == rec["Prediksi"]
        c_cell = ws.cell(r, 10)
        if cocok:
            c_cell.fill = PatternFill("solid", fgColor="EDF7ED")
            c_cell.font = Font(name=FONT_NAME, size=10, bold=True, color="1B5E20")
        else:
            c_cell.fill = PatternFill("solid", fgColor="FEF1F1")
            c_cell.font = Font(name=FONT_NAME, size=10, bold=True, color="9E1F1F")

        # Highlight peringatan status
        if rec["Status"] == "peringatan":
            st_cell = ws.cell(r, 17)
            st_cell.fill = PatternFill("solid", fgColor="FFF8E1")
            st_cell.font = Font(name=FONT_NAME, size=10, bold=True, color="8A5300")

        ws.row_dimensions[r].height = 20

    end_row = start_row + len(data) - 1
    ws.freeze_panes = f"A{start_row}"
    ws.auto_filter.ref = f"A{header_row}:{get_column_letter(last_col)}{max(end_row, header_row)}"

    auto_fit_columns(
        ws,
        overrides={
            1: 6,
            2: 11,
            3: 13,
            4: 13,
            5: 13.5,
            6: 14.5,
            7: 11,
            8: 11,
            9: 13.5,
            10: 9.5,
            11: 9.5,
            12: 9.5,
            13: 9.5,
            14: 11,
            15: 16,
            16: 10,
            17: 12,
            18: 44,
        },
    )
    return start_row, end_row


def build_summary_sheet(
    ws,
    paket: dict,
    all_bounds: tuple[int, int],
    grade_bounds: dict[str, tuple[int, int]],
) -> None:
    ws.title = "Ringkasan"
    ws.sheet_properties.tabColor = COLOR_PRIMARY
    ws.views.sheetView[0].showGridLines = True

    all_s, all_e = all_bounds
    metrik = paket.get("metrik", {})
    param = paket.get("parameter", {})

    # Title Banner
    ws.merge_cells("A1:M1")
    title_cell = ws["A1"]
    title_cell.value = "Ringkasan Hasil Prediksi Model AI — Grading Mangga Harumanis"
    title_cell.font = Font(name=FONT_NAME, size=15, bold=True, color=COLOR_HEADER_TEXT)
    title_cell.fill = PatternFill("solid", fgColor=COLOR_PRIMARY)
    title_cell.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[1].height = 34

    ws.merge_cells("A2:M2")
    sub_cell = ws["A2"]
    sub_cell.value = "Sumber model: model_grading_harumanis.joblib  |  Dataset: mangga harumanis dataset.csv (Kaggle: mohdnazuan)"
    sub_cell.font = Font(name=FONT_NAME, size=9.5, italic=True, color="3B4A39")
    sub_cell.fill = PatternFill("solid", fgColor=COLOR_SUBTITLE_BG)
    sub_cell.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[2].height = 20

    # --- Section 1: Info Model (A4:D12) ---
    ws.merge_cells("A4:D4")
    s1 = ws["A4"]
    s1.value = "1. Informasi Model (.joblib)"
    s1.font = Font(name=FONT_NAME, size=11, bold=True, color=COLOR_HEADER_TEXT)
    s1.fill = PatternFill("solid", fgColor=COLOR_DARK)
    s1.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[4].height = 24

    info_rows = [
        ("Algoritma Terpilih", str(paket.get("nama_model", "-"))),
        ("Parameter Tuning (1-SE)", f"C={param.get('model__C')}, gamma={param.get('model__gamma')}, class_weight={param.get('model__class_weight')}"),
        ("Total Data / Latih / Uji", f"{metrik.get('n_data')} / {metrik.get('n_latih')} / {metrik.get('n_uji')} buah"),
        ("F1 Macro CV (Data Latih)", f"{metrik.get('f1_cv_data_latih', 0):.3f}"),
        ("Akurasi Data Uji (Holdout)", f"{metrik.get('akurasi_holdout', 0):.2%}"),
        ("F1 Macro Data Uji (Holdout)", f"{metrik.get('f1_macro_holdout', 0):.3f}"),
        ("Versi scikit-learn", str(paket.get("versi_sklearn", "-"))),
        ("Tanggal Latih", str(paket.get("tanggal_latih", "-"))),
    ]
    for i, (k, v) in enumerate(info_rows, start=5):
        ws.merge_cells(start_row=i, start_column=1, end_row=i, end_column=2)
        ws.merge_cells(start_row=i, start_column=3, end_row=i, end_column=4)
        ck = ws.cell(i, 1, k)
        cv = ws.cell(i, 3, v)
        bg = PatternFill("solid", fgColor=COLOR_ALT_ROW if i % 2 == 0 else "FFFFFF")
        ck.font = Font(name=FONT_NAME, size=10, bold=True, color=COLOR_DARK)
        cv.font = Font(name=FONT_NAME, size=10, color=COLOR_DARK)
        ck.alignment = Alignment(horizontal="left", vertical="center", indent=1)
        cv.alignment = Alignment(horizontal="left", vertical="center", indent=1)
        for col in range(1, 5):
            ws.cell(i, col).fill = bg
            ws.cell(i, col).border = CELL_BORDER
        ws.row_dimensions[i].height = 20

    # --- Section 2: Matriks Konfusi (F4:J9) ---
    ws.merge_cells("F4:J4")
    s2 = ws["F4"]
    s2.value = "2. Matriks Konfusi (Asli vs Prediksi Model)"
    s2.font = Font(name=FONT_NAME, size=11, bold=True, color=COLOR_HEADER_TEXT)
    s2.fill = PatternFill("solid", fgColor=COLOR_DARK)
    s2.alignment = Alignment(horizontal="left", vertical="center", indent=1)

    cm_headers = ["Asli \\ Prediksi", "Pred. A", "Pred. B", "Pred. C", "Total Asli"]
    for idx, h in enumerate(cm_headers, start=6):
        ws.cell(5, idx, h)
    style_header_row(ws, 5, 6, 10, COLOR_PRIMARY)

    for r_idx, actual in enumerate(["A", "B", "C"]):
        r = 6 + r_idx
        lbl = ws.cell(r, 6, f"Asli {actual}")
        lbl.font = Font(name=FONT_NAME, size=10, bold=True, color=GRADE_STYLE[actual]["fg"])
        lbl.fill = PatternFill("solid", fgColor=GRADE_STYLE[actual]["bg"])
        lbl.alignment = Alignment(horizontal="center", vertical="center")
        lbl.border = CELL_BORDER
        for c_idx, pred in enumerate(["A", "B", "C"]):
            col = 7 + c_idx
            cell = ws.cell(
                r,
                col,
                f"=COUNTIFS('Semua Data'!$H${all_s}:$H${all_e},\"{actual}\",'Semua Data'!$I${all_s}:$I${all_e},\"{pred}\")",
            )
            cell.alignment = Alignment(horizontal="center", vertical="center")
            cell.border = CELL_BORDER
            cell.number_format = "0"
            if actual == pred:
                cell.fill = PatternFill("solid", fgColor="D9F0DA")
                cell.font = Font(name=FONT_NAME, size=10.5, bold=True, color="1B5E20")
            else:
                cell.fill = PatternFill("solid", fgColor="FFFFFF")
                cell.font = Font(name=FONT_NAME, size=10, color=COLOR_DARK)
        tot = ws.cell(r, 10, f"=SUM(G{r}:I{r})")
        tot.font = Font(name=FONT_NAME, size=10, bold=True, color=COLOR_DARK)
        tot.fill = PatternFill("solid", fgColor=COLOR_ALT_ROW)
        tot.alignment = Alignment(horizontal="center", vertical="center")
        tot.border = CELL_BORDER
        tot.number_format = "0"

    # Total Prediksi row
    tot_lbl = ws.cell(9, 6, "Total Prediksi")
    tot_lbl.font = Font(name=FONT_NAME, size=10, bold=True, color=COLOR_DARK)
    tot_lbl.fill = PatternFill("solid", fgColor=COLOR_ALT_ROW)
    tot_lbl.alignment = Alignment(horizontal="center", vertical="center")
    tot_lbl.border = CELL_BORDER
    for col in range(7, 11):
        cl = get_column_letter(col)
        c = ws.cell(9, col, f"=SUM({cl}6:{cl}8)")
        c.font = Font(name=FONT_NAME, size=10, bold=True, color=COLOR_DARK)
        c.fill = PatternFill("solid", fgColor=COLOR_ALT_ROW)
        c.alignment = Alignment(horizontal="center", vertical="center")
        c.border = CELL_BORDER
        c.number_format = "0"

    # Akurasi keseluruhan (in-sample) note box below confusion matrix (F11:J12)
    ws.merge_cells("F11:H11")
    ak_lbl = ws["F11"]
    ak_lbl.value = "Akurasi pada seluruh 105 data (in-sample)*"
    ak_lbl.font = Font(name=FONT_NAME, size=9.5, bold=True, color=COLOR_DARK)
    ak_lbl.fill = PatternFill("solid", fgColor=COLOR_SUBTITLE_BG)
    ak_lbl.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    for col in range(6, 9):
        ws.cell(11, col).border = CELL_BORDER
        ws.cell(11, col).fill = PatternFill("solid", fgColor=COLOR_SUBTITLE_BG)

    ws.merge_cells("I11:J11")
    ak_val = ws["I11"]
    ak_val.value = f"=COUNTIF('Semua Data'!$J${all_s}:$J${all_e},\"Ya\")/COUNTA('Semua Data'!$A${all_s}:$A${all_e})"
    ak_val.number_format = "0.0%"
    ak_val.font = Font(name=FONT_NAME, size=11, bold=True, color=COLOR_PRIMARY)
    ak_val.fill = PatternFill("solid", fgColor=COLOR_SUBTITLE_BG)
    ak_val.alignment = Alignment(horizontal="center", vertical="center")
    for col in range(9, 11):
        ws.cell(11, col).border = CELL_BORDER
        ws.cell(11, col).fill = PatternFill("solid", fgColor=COLOR_SUBTITLE_BG)

    # --- Section 3: Distribusi & Akurasi per Grade (A14:F19) ---
    ws.merge_cells("A14:F14")
    s3 = ws["A14"]
    s3.value = "3. Distribusi & Performa per Grade"
    s3.font = Font(name=FONT_NAME, size=11, bold=True, color=COLOR_HEADER_TEXT)
    s3.fill = PatternFill("solid", fgColor=COLOR_DARK)
    s3.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[14].height = 24

    dist_headers = [
        "Grade",
        "Jumlah Asli",
        "Jumlah Prediksi",
        "Prediksi Cocok",
        "Recall (Asli)",
        "Precision (Prediksi)",
    ]
    for idx, h in enumerate(dist_headers, start=1):
        ws.cell(15, idx, h)
    style_header_row(ws, 15, 1, 6, COLOR_PRIMARY)

    for i, g in enumerate(["A", "B", "C"]):
        r = 16 + i
        cg = ws.cell(r, 1, g)
        cg.font = Font(name=FONT_NAME, size=10.5, bold=True, color=GRADE_STYLE[g]["fg"])
        cg.fill = PatternFill("solid", fgColor=GRADE_STYLE[g]["bg"])
        cg.alignment = Alignment(horizontal="center", vertical="center")
        cg.border = CELL_BORDER

        c_asli = ws.cell(r, 2, f"=COUNTIF('Semua Data'!$H${all_s}:$H${all_e},\"{g}\")")
        c_pred = ws.cell(r, 3, f"=COUNTIF('Semua Data'!$I${all_s}:$I${all_e},\"{g}\")")
        c_ok = ws.cell(r, 4, f"=COUNTIFS('Semua Data'!$H${all_s}:$H${all_e},\"{g}\",'Semua Data'!$I${all_s}:$I${all_e},\"{g}\")")
        c_rec = ws.cell(r, 5, f"=IF(B{r}=0,0,D{r}/B{r})")
        c_pre = ws.cell(r, 6, f"=IF(C{r}=0,0,D{r}/C{r})")

        for cell, fmt in [(c_asli, "0"), (c_pred, "0"), (c_ok, "0"), (c_rec, "0.0%"), (c_pre, "0.0%")]:
            cell.number_format = fmt
            cell.font = Font(name=FONT_NAME, size=10, color=COLOR_DARK)
            cell.alignment = Alignment(horizontal="center", vertical="center")
            cell.border = CELL_BORDER
            cell.fill = PatternFill("solid", fgColor="FFFFFF" if i % 2 == 0 else COLOR_ALT_ROW)
        ws.row_dimensions[r].height = 22

    # Total row 19
    ws.cell(19, 1, "Total / Rata-rata").font = Font(name=FONT_NAME, size=10, bold=True, color=COLOR_DARK)
    ws.cell(19, 1).alignment = Alignment(horizontal="center", vertical="center")
    ws.cell(19, 2, "=SUM(B16:B18)").number_format = "0"
    ws.cell(19, 3, "=SUM(C16:C18)").number_format = "0"
    ws.cell(19, 4, "=SUM(D16:D18)").number_format = "0"
    ws.cell(19, 5, "=AVERAGE(E16:E18)").number_format = "0.0%"
    ws.cell(19, 6, "=AVERAGE(F16:F18)").number_format = "0.0%"
    for col in range(1, 7):
        cell = ws.cell(19, col)
        cell.font = Font(name=FONT_NAME, size=10, bold=True, color=COLOR_DARK)
        cell.fill = PatternFill("solid", fgColor=COLOR_SUBTITLE_BG)
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = CELL_BORDER
    ws.row_dimensions[19].height = 22

    # --- Section 4: Statistik Ukuran Fisik per Grade Prediksi (A21:M25) ---
    ws.merge_cells("A21:M21")
    s4 = ws["A21"]
    s4.value = "4. Statistik Ukuran Fisik per Grade (berdasarkan Prediksi Model .joblib)"
    s4.font = Font(name=FONT_NAME, size=11, bold=True, color=COLOR_HEADER_TEXT)
    s4.fill = PatternFill("solid", fgColor=COLOR_DARK)
    s4.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[21].height = 24

    stat_headers = [
        "Grade",
        "Berat Min (g)",
        "Berat Rata-rata",
        "Berat Max (g)",
        "Panjang Min (cm)",
        "Panjang Rata-rata",
        "Panjang Max (cm)",
        "Lingkar Min (cm)",
        "Lingkar Rata-rata",
        "Lingkar Max (cm)",
        "Vol. Rata-rata (cm³)",
        "Density Rata-rata",
        "Rasio L/C Rata-rata",
    ]
    for idx, h in enumerate(stat_headers, start=1):
        ws.cell(22, idx, h)
    style_header_row(ws, 22, 1, 13, COLOR_PRIMARY)

    for i, g in enumerate(["A", "B", "C"]):
        r = 23 + i
        sheet_name = f"Grade {g}"
        gs, ge = grade_bounds[g]

        cg = ws.cell(r, 1, g)
        cg.font = Font(name=FONT_NAME, size=10.5, bold=True, color=GRADE_STYLE[g]["fg"])
        cg.fill = PatternFill("solid", fgColor=GRADE_STYLE[g]["bg"])
        cg.alignment = Alignment(horizontal="center", vertical="center")
        cg.border = CELL_BORDER

        formulas = [
            (f"=MIN('{sheet_name}'!B{gs}:B{ge})", "0.0"),
            (f"=AVERAGE('{sheet_name}'!B{gs}:B{ge})", "0.0"),
            (f"=MAX('{sheet_name}'!B{gs}:B{ge})", "0.0"),
            (f"=MIN('{sheet_name}'!C{gs}:C{ge})", "0.0"),
            (f"=AVERAGE('{sheet_name}'!C{gs}:C{ge})", "0.0"),
            (f"=MAX('{sheet_name}'!C{gs}:C{ge})", "0.0"),
            (f"=MIN('{sheet_name}'!D{gs}:D{ge})", "0.0"),
            (f"=AVERAGE('{sheet_name}'!D{gs}:D{ge})", "0.0"),
            (f"=MAX('{sheet_name}'!D{gs}:D{ge})", "0.0"),
            (f"=AVERAGE('{sheet_name}'!E{gs}:E{ge})", "#,##0.0"),
            (f"=AVERAGE('{sheet_name}'!F{gs}:F{ge})", "0.0000"),
            (f"=AVERAGE('{sheet_name}'!G{gs}:G{ge})", "0.000"),
        ]
        for offset, (formula, fmt) in enumerate(formulas, start=2):
            c = ws.cell(r, offset, formula)
            c.number_format = fmt
            c.font = Font(name=FONT_NAME, size=10, color=COLOR_DARK)
            c.alignment = Alignment(horizontal="center", vertical="center")
            c.border = CELL_BORDER
            c.fill = PatternFill("solid", fgColor="FFFFFF" if i % 2 == 0 else COLOR_ALT_ROW)
        ws.row_dimensions[r].height = 22

    # Note box (A27:M29)
    ws.merge_cells("A27:M29")
    note = ws["A27"]
    note.value = (
        "*Catatan Penting:\n"
        "• File model_grading_harumanis.joblib tidak menyimpan baris data mentah, sehingga tabel ini dibuat dengan menjalankan prediksi model .joblib "
        "terhadap seluruh 105 baris di 'mangga harumanis dataset.csv'.\n"
        "• Evaluasi pada seluruh 105 data ini mencakup 84 data latih yang sudah pernah dilihat model (in-sample), sehingga angkanya tampak lebih tinggi "
        f"dibanding akurasi data uji murni (Holdout = {metrik.get('akurasi_holdout', 0):.2%}, n = {metrik.get('n_uji', 21)} buah)."
    )
    note.font = Font(name=FONT_NAME, size=9.5, color=COLOR_NOTE_TEXT)
    note.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
    note_fill = PatternFill("solid", fgColor=COLOR_NOTE_BG)
    note_border = Border(
        left=Side(style="medium", color="E5B64C"),
        right=THIN_SIDE,
        top=THIN_SIDE,
        bottom=THIN_SIDE,
    )
    for rr in range(27, 30):
        for cc in range(1, 14):
            ws.cell(rr, cc).fill = note_fill
            ws.cell(rr, cc).border = note_border
    ws.row_dimensions[27].height = 18
    ws.row_dimensions[28].height = 22
    ws.row_dimensions[29].height = 22

    # Bar chart: Jumlah Asli vs Prediksi Model per Grade
    chart = BarChart()
    chart.type = "col"
    chart.grouping = "clustered"
    chart.title = "Distribusi Grade: Asli vs Prediksi Model"
    chart.y_axis.title = "Jumlah Buah"
    chart.x_axis.title = "Grade"
    chart.style = 10
    data_ref = Reference(ws, min_col=2, max_col=3, min_row=15, max_row=18)
    cats_ref = Reference(ws, min_col=1, min_row=16, max_row=18)
    chart.add_data(data_ref, titles_from_data=True)
    chart.set_categories(cats_ref)
    chart.series[0].graphicalProperties.solidFill = "2E7D32"
    chart.series[1].graphicalProperties.solidFill = "F0A500"
    chart.width = 18
    chart.height = 9
    chart.legend.position = "b"
    ws.add_chart(chart, "A31")

    # Set neat column widths
    widths = {
        1: 11,
        2: 14,
        3: 15,
        4: 14,
        5: 14,
        6: 16,
        7: 15,
        8: 14,
        9: 15,
        10: 14,
        11: 16,
        12: 15,
        13: 16,
    }
    for col_idx, w in widths.items():
        ws.column_dimensions[get_column_letter(col_idx)].width = w


def main() -> None:
    if not CSV_PATH.exists():
        raise FileNotFoundError(f"Dataset CSV tidak ditemukan: {CSV_PATH}")

    paket = muat_paket_model(DEFAULT_MODEL_PATH)
    df_raw = pd.read_csv(CSV_PATH)
    df_raw.columns = [str(c).strip() for c in df_raw.columns]

    pred_df = build_data_rows(paket, df_raw)

    wb = openpyxl.Workbook()
    ws_summary = wb.active

    # Sheet per grade (urut keyakinan tertinggi -> terendah)
    grade_bounds: dict[str, tuple[int, int]] = {}
    for g in ["A", "B", "C"]:
        sub = (
            pred_df[pred_df["Prediksi"] == g]
            .sort_values(["Keyakinan", "Weight"], ascending=[False, False])
            .reset_index(drop=True)
        )
        n_match = int((sub["Grade_Asli"] == g).sum())
        subtitle = (
            f"Menampilkan {len(sub)} buah yang diprediksi Grade {g} oleh model .joblib "
            f"({n_match} cocok dengan label asli) — diurutkan dari keyakinan tertinggi."
        )
        grade_bounds[g] = write_data_sheet(
            wb,
            title=f"Grade {g}",
            subtitle=subtitle,
            data=sub,
            header_hex=GRADE_STYLE[g]["head"],
            tab_hex=GRADE_STYLE[g]["tab"],
        )

    all_subtitle = (
        f"Seluruh {len(pred_df)} baris dari 'mangga harumanis dataset.csv' "
        "beserta hasil prediksi, probabilitas, fitur turunan, dan status dari model_grading_harumanis.joblib."
    )
    all_bounds = write_data_sheet(
        wb,
        title="Semua Data",
        subtitle=all_subtitle,
        data=pred_df,
        header_hex=COLOR_DARK,
        tab_hex="455A64",
    )

    build_summary_sheet(ws_summary, paket, all_bounds, grade_bounds)

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    wb.save(OUTPUT_PATH)

    print("Excel berhasil dibuat:", OUTPUT_PATH)
    print("Ringkasan prediksi per Grade:")
    print(pred_df["Prediksi"].value_counts().sort_index().to_string())
    cocok_total = int((pred_df["Grade_Asli"] == pred_df["Prediksi"]).sum())
    print(f"Cocok total (in-sample): {cocok_total}/{len(pred_df)} ({cocok_total/len(pred_df):.2%})")
    print("Peringatan status:", int((pred_df["Status"] == "peringatan").sum()))


if __name__ == "__main__":
    main()
