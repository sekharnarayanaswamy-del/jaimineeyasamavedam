#!/usr/bin/env python3
"""
Export a Samam-level Rishi, Devata & Chandas (RDC) Classification Table
from Samhita_ast.json to CSV and Excel (.xlsx) for scholarly use and
Pada-cheda quality auditing.

Usage:
    python scripts/export_samam_rdc_table.py
"""
import csv
import json
import re
from pathlib import Path
import openpyxl

ROOT_DIR = Path(__file__).resolve().parents[1]
DEFAULT_AST = ROOT_DIR / "data" / "corpora" / "samhita" / "02_ast" / "Samhita_ast.json"
OUT_CSV = ROOT_DIR / "data" / "corpora" / "samhita" / "03_reconciliation" / "JSV_Samam_RDC_Table.csv"
OUT_XLSX = ROOT_DIR / "data" / "corpora" / "samhita" / "03_reconciliation" / "JSV_Samam_RDC_Table.xlsx"


def _sorted_keys(d: dict, prefix: str) -> list:
    def key_fn(k):
        m = re.search(r"(\d+)$", k)
        return (int(m.group(1)) if m else 999999, k)
    return sorted([k for k in d.keys() if k.startswith(prefix) and isinstance(d[k], dict)], key=key_fn)


def _as_list(val) -> list:
    if isinstance(val, list):
        return [str(x).strip() for x in val if str(x).strip()]
    if isinstance(val, str) and val.strip():
        return [val.strip()]
    return []


def audit_flags(rishi: str, devata: str, chandas: str, raw_meta: str) -> str:
    flags = []
    if not rishi:
        flags.append("MISSING_RISHI")
    if not devata:
        flags.append("MISSING_DEVATA")
    if not chandas:
        flags.append("MISSING_CHANDAS")
    for label, val in (("RISHI", rishi), ("DEVATA", devata), ("CHANDAS", chandas)):
        if any(tok in val for tok in ("द्वयोः", "त्रयाणां", "त्रयाणाम्", "।।")):
            flags.append(f"UNSPLIT_{label}")
    if raw_meta and raw_meta.strip() and not (rishi or devata or chandas):
        flags.append("EMPTY_PARSED")
    return "; ".join(flags)


def main():
    with open(DEFAULT_AST, encoding="utf-8") as f:
        ast = json.load(f)

    supersections = ast.get("supersection") or ast.get("supersections") or {}
    rows = []
    global_samam = 0

    for ss_k in _sorted_keys(supersections, "supersection_"):
        ss = supersections[ss_k]
        p_num = int(re.search(r"(\d+)$", ss_k).group(1))
        p_title = ss.get("supersection_title", ss_k)
        sections = ss.get("sections", {})

        for sec_k in _sorted_keys(sections, "section_"):
            sec = sections[sec_k]
            k_num = int(re.search(r"(\d+)$", sec_k).group(1))
            k_title = sec.get("section_title", sec_k)
            subsections = sec.get("subsections", {})

            khanda_samam_num = 0
            for sub_k in _sorted_keys(subsections, "subsection_"):
                sub = subsections[sub_k]
                rik_id = str(sub.get("rik_id", "")).strip()
                raw_meta = (sub.get("saman_metadata") or "").strip()
                hdr_obj = sub.get("header") or {}
                hdr_title = (hdr_obj.get("header") if isinstance(hdr_obj, dict) else str(hdr_obj)).strip()

                s_rishis = _as_list(sub.get("saman_rishi"))
                s_devatas = _as_list(sub.get("saman_devata"))
                s_chandas = _as_list(sub.get("saman_chandas"))

                r_rishi = "; ".join(_as_list(sub.get("rik_rishi")))
                r_devata = "; ".join(_as_list(sub.get("rik_devata")))
                r_chandas = "; ".join(_as_list(sub.get("rik_chandas")))

                mantra_sets = sub.get("corrected-mantra_sets") or sub.get("mantra_sets") or []
                clauses = [c.strip() for c in re.split(r"\s*।।\s*", raw_meta.strip(" ।॥")) if c.strip()] if raw_meta else []
                n_entries = max(len(mantra_sets), len(clauses), 1)
                for idx in range(1, n_entries + 1):
                    global_samam += 1
                    khanda_samam_num += 1
                    ms = mantra_sets[idx - 1] if idx - 1 < len(mantra_sets) else (mantra_sets[0] if mantra_sets else {})
                    s_name = ((ms.get("samam_name") or "").strip() if isinstance(ms, dict) else "") or hdr_title
                    s_id = str(khanda_samam_num)

                    # Match per-Samam RDC index (or join all if alternatives expanded)
                    if n_entries == 1 and len(s_rishis) > 1:
                        i_r = "; ".join(s_rishis)
                    else:
                        i_r = s_rishis[idx - 1] if idx - 1 < len(s_rishis) else (s_rishis[-1] if s_rishis else "")
                    if n_entries == 1 and len(s_devatas) > 1:
                        i_d = "; ".join(s_devatas)
                    else:
                        i_d = s_devatas[idx - 1] if idx - 1 < len(s_devatas) else (s_devatas[-1] if s_devatas else "")
                    if n_entries == 1 and len(s_chandas) > 1:
                        i_c = "; ".join(s_chandas)
                    else:
                        i_c = s_chandas[idx - 1] if idx - 1 < len(s_chandas) else (s_chandas[-1] if s_chandas else "")

                    rows.append({
                        "Global_Samam_Num": global_samam,
                        "P.K.S": f"{p_num}.{k_num}.{s_id}",
                        "Patha_Name": p_title,
                        "Khanda": k_title,
                        "Rik_ID": rik_id,
                        "Samam_Name": s_name,
                        "Saman_Rishi": i_r,
                        "Saman_Devata": i_d,
                        "Saman_Chandas": i_c,
                        "Rik_Rishi": r_rishi,
                        "Rik_Devata": r_devata,
                        "Rik_Chandas": r_chandas,
                        "Saman_Metadata_Raw": raw_meta,
                        "Audit_Flags": audit_flags(i_r, i_d, i_c, raw_meta),
                    })

    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = list(rows[0].keys())
    with open(OUT_CSV, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Samam_RDC"
    ws.append(fieldnames)
    for r in rows:
        ws.append([r[c] for c in fieldnames])
    wb.save(OUT_XLSX)

    flagged = [r for r in rows if r["Audit_Flags"]]
    print(f"Exported {len(rows)} Samam rows -> {OUT_CSV.relative_to(ROOT_DIR)} and {OUT_XLSX.relative_to(ROOT_DIR)}")
    print(f"Unique Saman Rishis: {len(set(r['Saman_Rishi'] for r in rows if r['Saman_Rishi']))}, "
          f"Devatas: {len(set(r['Saman_Devata'] for r in rows if r['Saman_Devata']))}, "
          f"Chandas: {len(set(r['Saman_Chandas'] for r in rows if r['Saman_Chandas']))}")
    print(f"Rows with audit flags: {len(flagged)}")
    for r in flagged[:15]:
        print(f"  [{r['P.K.S']}] {r['Audit_Flags']} | raw={r['Saman_Metadata_Raw']}")


if __name__ == "__main__":
    main()
