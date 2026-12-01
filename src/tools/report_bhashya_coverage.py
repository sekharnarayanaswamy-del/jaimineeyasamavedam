#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Report Sāyaṇa Bhāṣyam coverage for every Rik in the JSV Saṃhitā and Āraṇyakam.

For each individual Rik (split on the ॥ N ॥ markers inside `rik_text`) this
script resolves the per-Rik `bhashyam_refs` entry to `sayana_bhashyam.json` and
classifies it as:

  AVAILABLE          - Sanskrit Sāyaṇa Bhāṣyam text present.
  NO_KSV_RIK         - No corresponding KSV Rik in the reconciliation table
                       (JSV/JUB-specific Rik) -> FLAGGED.
  KSV_NO_BHASHYA     - KSV Rik exists, but no Sanskrit bhāṣya text was found
                       (currently non-RV-parallel KSV mantras).
  RV_ONLY_NO_BHASHYA - RV parallel known, but no bhāṣya text.
  NO_ENTRY           - No dataset entry at all.

Outputs (under data/output/):
  JSV_Sayana_Bhashya_Coverage.xlsx   (Summary, Flagged_No_KSV, KSV_No_Bhashya,
                                      Unique_KSV_Pending, Full_Index)
  JSV_Sayana_Bhashya_No_KSV.csv
  JSV_Sayana_Bhashya_KSV_Pending.csv
  JSV_Sayana_Bhashya_Coverage.md
"""

from __future__ import annotations

import csv
import json
import re
from collections import Counter
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parents[2]
BHASHYAM_PATH = ROOT / "data" / "corpora" / "bhashyam" / "sayana_bhashyam.json"
VEDA_ANUKRITI_PATH = ROOT / "data" / "archive" / "legacy_2026" / "input" / "veda_anukriti - Jitendra Bansal.xlsx"
OUT_DIR = ROOT / "data" / "output"

CORPORA = [
    ("Saṃhitā", ROOT / "data" / "corpora" / "samhita" / "02_ast" / "Samhita_ast.json"),
    ("Āraṇyakam", ROOT / "data" / "corpora" / "aaranam" / "04_canonical" / "Aaranam_vargeekaran.json"),
]

DEVA_TO_ASCII = str.maketrans("०१२३४५६७८९", "0123456789")

STATUS_AVAILABLE = "AVAILABLE"
STATUS_NO_KSV = "NO_KSV_RIK"
STATUS_KSV_EMPTY = "KSV_NO_BHASHYA"
STATUS_RV_EMPTY = "RV_ONLY_NO_BHASHYA"
STATUS_NO_ENTRY = "NO_ENTRY"


def split_riks(rik_text: str) -> list[tuple[int | None, str]]:
    """Split a subsection's rik_text into individual Riks on ॥ N ॥ markers."""
    chunks = re.split(r"(॥\s*[०-९\d]+\s*॥)", str(rik_text or ""))
    out: list[tuple[int | None, str]] = []
    current = ""
    for chunk in chunks:
        current += chunk
        m = re.match(r"^॥\s*([०-९\d]+)\s*॥$", chunk.strip())
        if m:
            out.append((int(m.group(1).translate(DEVA_TO_ASCII)), current.strip()))
            current = ""
    if current.strip():
        out.append((None, current.strip()))
    return out


def clean_rik_display(text: str) -> str:
    """Remove Vedic accents / svara markers / HTML for readable reports."""
    s = re.sub(r"<[^>]+>", "", str(text or ""))
    s = re.sub(r"[\u0951-\u0954\u1cd0-\u1cff]", "", s)  # Vedic accents
    s = re.sub(r"\(\d+\)", "", s)                        # (2)-style svara markers
    s = re.sub(r"[ \t]+", " ", s)
    return s.strip()


def ref_key(ref: dict) -> str | None:
    if ref.get("bhashyam_key") is not None:
        return str(ref["bhashyam_key"])
    if ref.get("ksv_num") is not None:
        return str(ref["ksv_num"])
    return None


def classify(ref: dict, entry: dict | None) -> str:
    has_text = bool(entry and (entry.get("sanskrit_bhashya") or "").strip())
    if has_text:
        return STATUS_AVAILABLE
    if entry is None:
        return STATUS_NO_ENTRY
    if ref.get("ksv_num") is not None:
        return STATUS_KSV_EMPTY
    if (ref.get("rv_ref") or entry.get("rv_ref") or "").strip():
        return STATUS_RV_EMPTY
    return STATUS_NO_KSV


def _normalize_rv_ref(raw: object) -> str:
    """Normalize a Ṛgveda reference such as '०६.०१६.१०' -> '6.16.10'."""
    if raw is None:
        return ""
    s = str(raw).strip().translate(DEVA_TO_ASCII)
    parts = re.findall(r"\d{1,2}\.\d{1,3}\.\d{1,3}", s)
    if not parts:
        return ""
    return ", ".join(dict.fromkeys(".".join(str(int(z)) for z in p.split(".")) for p in parts))


def load_veda_anukriti_rv_map() -> dict[int, str]:
    """Load KSV Mantra # -> RV reference mapping from the veda_anukriti SAM sheet."""
    if not VEDA_ANUKRITI_PATH.exists():
        return {}
    wb = load_workbook(VEDA_ANUKRITI_PATH, read_only=True, data_only=True)
    if "SAM" not in wb.sheetnames:
        return {}
    ws = wb["SAM"]
    mapping: dict[int, str] = {}
    for row in ws.iter_rows(min_row=2, values_only=True):
        if not row or row[0] is None:
            continue
        try:
            ksv_num = int(str(row[0]).strip().translate(DEVA_TO_ASCII))
        except ValueError:
            continue
        rv = _normalize_rv_ref(row[11] if len(row) > 11 else None)
        if rv:
            mapping[ksv_num] = rv
    return mapping


def collect_rows() -> list[dict]:
    entries = json.loads(BHASHYAM_PATH.read_text(encoding="utf-8")).get("entries", {})
    va_rv_map = load_veda_anukriti_rv_map()
    rows: list[dict] = []

    for corpus, path in CORPORA:
        data = json.loads(path.read_text(encoding="utf-8"))
        supersections = data.get("supersection", {})
        for ss_id in sorted(supersections, key=lambda x: int(x.split("_")[1])):
            ss = supersections[ss_id]
            ss_title = ss.get("supersection_title", ss_id)
            sections = ss.get("sections", {})
            for sec_id in sorted((k for k in sections if k != "count"),
                                 key=lambda x: int(x.split("_")[1])):
                sec = sections[sec_id]
                sec_title = sec.get("section_title", sec_id)
                subsections = sec.get("subsections", {})
                for sub_id in sorted(subsections, key=lambda x: int(x.split("_")[1])):
                    sub = subsections[sub_id]
                    rik_text = sub.get("rik_text") or ""
                    if not rik_text.strip():
                        continue
                    riks = split_riks(rik_text)
                    refs = sub.get("bhashyam_refs") or []
                    header = (sub.get("header") or {}).get("header", "")
                    for idx, (rik_num, rik_body) in enumerate(riks):
                        ref = refs[idx] if idx < len(refs) else {}
                        key = ref_key(ref)
                        entry = entries.get(key) if key is not None else None
                        status = classify(ref, entry)

                        ksv_num = ref.get("ksv_num")
                        rv_ref = (ref.get("rv_ref") or (entry or {}).get("rv_ref", "") or "").strip()
                        if not rv_ref and ksv_num is not None:
                            rv_ref = va_rv_map.get(int(ksv_num), "")
                        if not rv_ref:
                            rv_ref = "tbd"
                        if status == STATUS_NO_KSV:
                            reason = "No corresponding KSV Rik (JSV/JUB-specific)"
                            note = ref.get("note", "") or ""
                            if note:
                                reason += f" — {note}"
                        elif status == STATUS_KSV_EMPTY:
                            reason = "KSV Rik exists; Sanskrit Sāyaṇa bhāṣya not yet sourced"
                        elif status == STATUS_RV_EMPTY:
                            reason = "RV parallel known; Sanskrit Sāyaṇa bhāṣya not yet sourced"
                        elif status == STATUS_NO_ENTRY:
                            reason = "No bhāṣyam dataset entry"
                        else:
                            reason = ""

                        rows.append({
                            "corpus": corpus,
                            "parva": ss_title,
                            "parva_id": ss_id,
                            "section": sec_title,
                            "section_id": sec_id,
                            "sama": header,
                            "subsection_id": sub_id,
                            "rik_no": rik_num,
                            "rik_id": ref.get("rik_id", sub.get("rik_id")),
                            "global_rik_num": ref.get("excel_grn"),
                            "ksv_num": ksv_num if ksv_num is not None else "",
                            "ksv_ref": ref.get("ksv_ref", "") or "",
                            "rv_ref": rv_ref,
                            "bhashyam_key": key or "",
                            "status": status,
                            "reason": reason,
                            "note": ref.get("note", "") or "",
                            "rik_text": clean_rik_display(rik_body),
                            "sanskrit_bhashya": (entry or {}).get("sanskrit_bhashya", "") or "",
                            "english_meaning": (entry or {}).get("english_meaning", "") or "",
                            "wikisource_url": (entry or {}).get("wikisource_url", "") or "",
                        })
    return rows


HEADERS = [
    ("corpus", "Corpus"),
    ("parva", "Parva / Prapāṭhaka"),
    ("section", "Khaṇḍa"),
    ("sama", "Sāma (header)"),
    ("rik_no", "Rik # (in sāma)"),
    ("rik_id", "Rik ID"),
    ("global_rik_num", "JSV Global Rik #"),
    ("ksv_num", "KSV Mantra #"),
    ("ksv_ref", "KSV Ref"),
    ("rv_ref", "RV Ref"),
    ("bhashyam_key", "Bhāṣyam Key"),
    ("status", "Status"),
    ("reason", "Reason / Flag"),
    ("note", "Reconciliation Note"),
    ("rik_text", "JSV Rik Text"),
    ("sanskrit_bhashya", "Sāyaṇa Bhāṣyam (Sanskrit)"),
    ("english_meaning", "English Meaning"),
    ("wikisource_url", "Source URL"),
]


def write_csv(path: Path, rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([label for _, label in HEADERS])
        for row in rows:
            writer.writerow([row.get(k, "") for k, _ in HEADERS])


def style_sheet(ws, freeze: str = "A2") -> None:
    header_fill = PatternFill("solid", fgColor="1F4E78")
    header_font = Font(bold=True, color="FFFFFF")
    for cell in ws[1]:
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(vertical="center", wrap_text=True)
    ws.freeze_panes = freeze
    ws.auto_filter.ref = ws.dimensions
    ws.row_dimensions[1].height = 30
    widths = {
        "A": 12, "B": 22, "C": 22, "D": 26, "E": 12, "F": 8, "G": 12,
        "H": 12, "I": 12, "J": 12, "K": 16, "L": 22, "M": 42, "N": 30,
        "O": 60, "P": 80, "Q": 60, "R": 40,
    }
    for col, width in widths.items():
        ws.column_dimensions[col].width = width


def add_rows_sheet(wb: Workbook, title: str, rows: list[dict], flag_fill: str | None = None) -> None:
    ws = wb.create_sheet(title)
    ws.append([label for _, label in HEADERS])
    for row in rows:
        ws.append([row.get(k, "") for k, _ in HEADERS])
    style_sheet(ws)
    if flag_fill:
        fill = PatternFill("solid", fgColor=flag_fill)
        for row in ws.iter_rows(min_row=2, max_row=ws.max_row):
            for cell in row:
                cell.fill = fill


def build_workbook(rows: list[dict], out_path: Path) -> None:
    available = [r for r in rows if r["status"] == STATUS_AVAILABLE]
    no_ksv = [r for r in rows if r["status"] == STATUS_NO_KSV]
    ksv_empty = [r for r in rows if r["status"] == STATUS_KSV_EMPTY]
    rv_empty = [r for r in rows if r["status"] == STATUS_RV_EMPTY]
    no_entry = [r for r in rows if r["status"] == STATUS_NO_ENTRY]

    unique_pending = {}
    for r in ksv_empty:
        k = str(r["ksv_num"])
        unique_pending.setdefault(k, r)

    wb = Workbook()
    ws = wb.active
    ws.title = "Summary"
    ws.append(["JSV Sāyaṇa Bhāṣyam Coverage"])
    ws["A1"].font = Font(bold=True, size=14)
    ws.append([])
    ws.append(["Metric", "Count"])
    for cell in ws[3]:
        cell.font = Font(bold=True)

    def add(metric, value):
        ws.append([metric, value])

    add("Total individual Riks (Saṃhitā + Āraṇyakam)", len(rows))
    add("Bhāṣya available", len(available))
    add("Missing bhāṣya (total)", len(rows) - len(available))
    add("  • Flagged: no corresponding KSV Rik", len(no_ksv))
    add("  • KSV Rik present, bhāṣya not sourced", len(ksv_empty))
    add("  • RV parallel known, bhāṣya not sourced", len(rv_empty))
    add("  • No dataset entry", len(no_entry))
    add("Unique KSV mantras pending bhāṣya", len(unique_pending))
    with_rv = sum(1 for r in rows if r["rv_ref"] != "tbd")
    add("Riks with Rigveda Reference (RV Ref)", with_rv)
    add("Riks without Rigveda Reference (\"tbd\")", len(rows) - with_rv)
    ws.append([])
    ws.append(["Per corpus", "Total Riks", "Available", "Missing"])
    for cell in ws[ws.max_row]:
        cell.font = Font(bold=True)
    for corpus, _ in CORPORA:
        c_rows = [r for r in rows if r["corpus"] == corpus]
        c_av = [r for r in c_rows if r["status"] == STATUS_AVAILABLE]
        ws.append([corpus, len(c_rows), len(c_av), len(c_rows) - len(c_av)])
    ws.column_dimensions["A"].width = 52
    ws.column_dimensions["B"].width = 18
    ws.column_dimensions["C"].width = 14
    ws.column_dimensions["D"].width = 14

    add_rows_sheet(wb, "Flagged_No_KSV", no_ksv, flag_fill="F8CBAD")
    add_rows_sheet(wb, "KSV_No_Bhashya", ksv_empty)
    add_rows_sheet(wb, "Unique_KSV_Pending", list(unique_pending.values()))
    add_rows_sheet(wb, "Full_Index", rows)

    wb.save(out_path)


def write_markdown(rows: list[dict], out_path: Path) -> None:
    available = [r for r in rows if r["status"] == STATUS_AVAILABLE]
    no_ksv = [r for r in rows if r["status"] == STATUS_NO_KSV]
    ksv_empty = [r for r in rows if r["status"] == STATUS_KSV_EMPTY]
    unique_pending = {}
    for r in ksv_empty:
        unique_pending.setdefault(str(r["ksv_num"]), r)

    lines = [
        "# JSV Sāyaṇa Bhāṣyam Coverage Report",
        "",
        f"- Total individual Riks (Saṃhitā + Āraṇyakam): **{len(rows)}**",
        f"- Bhāṣya available: **{len(available)}**",
        f"- Missing bhāṣya: **{len(rows) - len(available)}**",
        f"  - No corresponding KSV Rik (flagged): **{len(no_ksv)}**",
        f"  - KSV Rik present but bhāṣya not sourced: **{len(ksv_empty)}** "
        f"({len(unique_pending)} unique KSV mantras)",
        "",
        "## Flagged: Riks with no corresponding KSV Rik",
        "",
        "| Corpus | Parva | Khaṇḍa | Sāma | Rik # | JSV # | Bhāṣyam key | Note |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in no_ksv:
        lines.append(
            "| {corpus} | {parva} | {section} | {sama} | {rik_no} | {global_rik_num} | "
            "{bhashyam_key} | {note} |".format(**r)
        )
    lines += [
        "",
        "## KSV Riks pending Sanskrit bhāṣya (unique)",
        "",
        "| KSV # | KSV Ref | RV Ref | English meaning shown | Source |",
        "|---|---|---|---|---|",
    ]
    for key in sorted(unique_pending, key=int):
        r = unique_pending[key]
        lines.append(
            f"| {key} | {r['ksv_ref']} | {r['rv_ref'] or '—'} | "
            f"{'yes' if r['english_meaning'] else 'no'} | {r['wikisource_url'] or '—'} |"
        )
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    rows = collect_rows()
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    counts = Counter(r["status"] for r in rows)
    print(f"Total individual Riks: {len(rows)}")
    for status in (STATUS_AVAILABLE, STATUS_NO_KSV, STATUS_KSV_EMPTY,
                   STATUS_RV_EMPTY, STATUS_NO_ENTRY):
        print(f"  {status:20s} {counts.get(status, 0)}")

    xlsx = OUT_DIR / "JSV_Sayana_Bhashya_Coverage.xlsx"
    write_csv(OUT_DIR / "JSV_Sayana_Bhashya_No_KSV.csv",
              [r for r in rows if r["status"] == STATUS_NO_KSV])
    write_csv(OUT_DIR / "JSV_Sayana_Bhashya_KSV_Pending.csv",
              [r for r in rows if r["status"] == STATUS_KSV_EMPTY])
    write_markdown(rows, OUT_DIR / "JSV_Sayana_Bhashya_Coverage.md")

    written_xlsx = xlsx
    try:
        build_workbook(rows, xlsx)
    except PermissionError:
        written_xlsx = OUT_DIR / "JSV_Sayana_Bhashya_Coverage_updated.xlsx"
        build_workbook(rows, written_xlsx)
        print(f"\n[WARNING] {xlsx} is open/locked in another application (e.g. Excel).")
        print(f"          Close Excel and re-run, or open the updated file below.")

    print(f"\nWrote:\n  {written_xlsx}")
    print(f"  {OUT_DIR / 'JSV_Sayana_Bhashya_No_KSV.csv'}")
    print(f"  {OUT_DIR / 'JSV_Sayana_Bhashya_KSV_Pending.csv'}")
    print(f"  {OUT_DIR / 'JSV_Sayana_Bhashya_Coverage.md'}")


if __name__ == "__main__":
    main()
