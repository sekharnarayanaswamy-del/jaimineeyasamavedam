#!/usr/bin/env python3
"""
Enrich AST JSONs (Samhita & Aaranam) with exact per-Rik KSV Sayana Bhashyam references.

Matches each individual Rik inside `sub_data['rik_text']` by normalized Sanskrit text
against the JSV-KSV Reconciliation Excel tables (preventing sequential pointer drift
on multi-Rik subsections) and populates `sub_data['bhashyam_refs']`.
"""

import json
import re
from difflib import SequenceMatcher
from pathlib import Path

try:
    import openpyxl
except ImportError:
    raise SystemExit("openpyxl is required")

ROOT = Path(__file__).resolve().parents[2]
BHASHYAM_JSON = ROOT / "data" / "corpora" / "bhashyam" / "sayana_bhashyam.json"
OVERRIDES_JSON = ROOT / "data" / "corpora" / "bhashyam" / "bhashyam_key_overrides.json"

TARGETS = [
    (
        "Samhita",
        ROOT / "data" / "corpora" / "samhita" / "02_ast" / "Samhita_ast.json",
        ROOT / "data" / "output" / "Rik Reconciliation table (JSV-KSV).xlsx",
    ),
    (
        "Aaranam",
        ROOT / "data" / "corpora" / "aaranam" / "04_canonical" / "Aaranam_vargeekaran.json",
        ROOT / "data" / "output" / "Rik Reconciliation table (JSV-KSV) - Aaranam_latest.xlsx",
    ),
]

DEVA_TO_ASCII = str.maketrans("०१२३४५६७८९", "0123456789")


def clean_rik(s: str) -> str:
    s = re.sub(r"\(\d+\)", "", str(s or ""))
    s = re.sub(r"[\u0951-\u0954\u1cd0-\u1cff\u0964\u0965\u0966-\u096f0-9\|।॥\-\s\.\(\)]", "", s)
    return s


def split_riks(rik_text: str) -> list[tuple[int | None, str]]:
    chunks = re.split(r"(॥\s*[०-९\d]+\s*॥)", str(rik_text or ""))
    riks: list[tuple[int | None, str]] = []
    cur = ""
    for ch in chunks:
        cur += ch
        m = re.match(r"^॥\s*([०-९\d]+)\s*॥$", ch.strip())
        if m:
            rnum = int(m.group(1).translate(DEVA_TO_ASCII))
            if cur.strip():
                riks.append((rnum, cur.strip()))
            cur = ""
    if cur.strip():
        riks.append((None, cur.strip()))
    return riks


def load_excel_rows(xls_path: Path) -> list[dict]:
    wb = openpyxl.load_workbook(xls_path, read_only=True, data_only=True)
    ws = wb.active
    rows = []
    for row in ws.iter_rows(min_row=3, values_only=True):
        if not row or row[0] is None or not row[4]:
            continue
        ksv_raw = str(row[6] or "").strip() if len(row) > 6 else ""
        m = re.search(r"[॥\|]\s*([०-९\d]+)\s*(?:-\s*\d+)?\s*$", ksv_raw)
        ksv_num = int(m.group(1).translate(DEVA_TO_ASCII)) if m else None
        note = ""
        if ksv_num is None and ksv_raw:
            note = ksv_raw
        rows.append(
            {
                "grn": int(row[0]),
                "rik_id": row[3],
                "clean_text": clean_rik(row[4]),
                "ksv_num": ksv_num,
                "note": note,
            }
        )
    return rows


def enrich_file(label: str, ast_path: Path, xls_path: Path, bhashyam_entries: dict, overrides: dict | None = None) -> None:
    if not ast_path.exists():
        print(f"[SKIP] Missing AST: {ast_path}")
        return
    xls_rows = load_excel_rows(xls_path)
    ast = json.loads(ast_path.read_text(encoding="utf-8"))
    label_overrides = (overrides or {}).get(label, {})

    total_riks = 0
    matched_riks = 0
    with_ksv = 0
    no_ksv = 0

    for ss_data in ast.get("supersection", {}).values():
        for sec_data in ss_data.get("sections", {}).values():
            for sub_data in sec_data.get("subsections", {}).values():
                rt = sub_data.get("rik_text", "")
                if not rt:
                    sub_data["bhashyam_refs"] = []
                    continue

                individual_riks = split_riks(rt)
                refs = []
                for idx, (rnum, rtext) in enumerate(individual_riks):
                    total_riks += 1
                    cr = clean_rik(rtext)
                    best = max(xls_rows, key=lambda er: SequenceMatcher(None, cr[:45], er["clean_text"][:45]).ratio())
                    ratio = SequenceMatcher(None, cr[:45], best["clean_text"][:45]).ratio()
                    if ratio < 0.72:
                        continue
                    matched_riks += 1
                    ksv_num = best["ksv_num"]
                    ov = label_overrides.get(str(best["grn"]), {}) if ksv_num is None else {}
                    bkey = ov.get("bhashyam_key")
                    entry_key = str(bkey) if bkey is not None else (str(ksv_num) if ksv_num else None)
                    entry = bhashyam_entries.get(entry_key, {}) if entry_key else {}
                    if ksv_num:
                        with_ksv += 1
                    else:
                        no_ksv += 1
                    ref_obj = {
                        "rik_id": rnum if rnum is not None else (sub_data.get("rik_ids") or [None])[min(idx, max(0, len(sub_data.get("rik_ids", [])) - 1))],
                        "excel_grn": best["grn"],
                        "ksv_num": ksv_num,
                        "ksv_ref": entry.get("ksv_ref", ""),
                        "rv_ref": ov.get("rv_ref") or entry.get("rv_ref", ""),
                        "note": best["note"],
                    }
                    if bkey is not None:
                        ref_obj["bhashyam_key"] = bkey
                    refs.append(ref_obj)

                sub_data["bhashyam_refs"] = refs
                rc_list = sub_data.get("rik_classifications") or []
                if len(rc_list) == len(refs):
                    for rc, ref in zip(rc_list, refs):
                        if ref["ksv_num"] is not None:
                            rc["KSV_Mantra_Num"] = ref["ksv_num"]

    ast_path.write_text(json.dumps(ast, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[{label}] Saved {ast_path.name}: total_riks={total_riks}, matched={matched_riks}, with_ksv={with_ksv}, no_ksv={no_ksv}")

    import sys
    if str(ROOT / "src") not in sys.path:
        sys.path.insert(0, str(ROOT / "src"))
    from core.manifest import compute_paths_sha256, record_stage

    out_hash_key = "canonical_sha256" if "04_canonical" in str(ast_path).replace("\\", "/") else "ast_sha256"
    record_stage(
        label.lower(),
        "enrich",
        hashes={
            "bhashyam_sha256": compute_paths_sha256([BHASHYAM_JSON]),
            out_hash_key: compute_paths_sha256([ast_path]),
        },
        extra={
            "target": str(ast_path.relative_to(ROOT)).replace("\\", "/"),
            "total_riks": total_riks,
            "matched_riks": matched_riks,
            "with_ksv": with_ksv,
            "no_ksv": no_ksv,
        },
    )


def main() -> None:
    bhashyam = json.loads(BHASHYAM_JSON.read_text(encoding="utf-8"))
    entries = bhashyam.get("entries", {})
    overrides = json.loads(OVERRIDES_JSON.read_text(encoding="utf-8")) if OVERRIDES_JSON.exists() else {}
    for label, ast_path, xls_path in TARGETS:
        enrich_file(label, ast_path, xls_path, entries, overrides=overrides)


if __name__ == "__main__":
    main()
