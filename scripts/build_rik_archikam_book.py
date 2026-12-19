#!/usr/bin/env python3
"""
Unified Purvarchikam + Uttararchikam Rik Book Generator (Devanagari)
--------------------------------------------------------------------
1. Loads Purvarchikam_out.json and Uttararchikam_out.json from data/corpora/Rik/02_ast/.
2. Enriches missing `rik_metadata` (Rishi, Devata, Chandas) using:
   - Samhita_ast.json & Aaranam_ast.json (authoritative JSV metadata)
   - Purvarchikam_out.json (existing JSV metadata)
   - Rik Reconciliation table (JSV-KSV).xlsx
   - Rik Reconciliation table - Uttararchikam (JSV-KSV).xlsx
3. Generates a comprehensive Rishi/Devata/Chandas Mismatch & Coverage Report:
   - data/corpora/Rik/06_reports/Rik_RDC_Mismatch_Report.md
   - data/corpora/Rik/06_reports/Rik_RDC_Mismatch_Report.csv
4. Combines Purvarchikam and Uttararchikam into:
   - data/corpora/Rik/02_ast/Purvarchikam_Uttararchikam_ast.json
5. Compiles the Book edition (180x228mm, twoside) via src/render.py in Color and/or BW.
"""

import argparse
import copy
import csv
import difflib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import openpyxl

ROOT_DIR = Path(__file__).resolve().parent.parent


def _strip_and_collapse(text: str) -> str:
    s = re.sub(r"\([^)]*\)", "", str(text))
    s = re.sub(r"[\ue000-\uf8ff\u0951-\u0954\u1cd0-\u1cff\ua8e0-\ua8ff]", "", s)
    s = re.sub(r"ॐ|ओ३म्|ओम्", "", s)
    s = re.sub(r"[।॥|\d०-९\s\.,;\-\u200c\u200d]", "", s)
    replacements = [
        ("आ", "अ"), ("ा", ""),
        ("ई", "इ"), ("ी", "ि"),
        ("ऊ", "उ"), ("ू", "ु"),
        ("ऐ", "ए"), ("ै", "े"),
        ("औ", "ओ"), ("ौ", "ो"),
        ("ः", ""), ("ं", ""), ("ँ", ""), ("्", ""),
    ]
    for old, new in replacements:
        s = s.replace(old, new)
    return s


def normalize_rik_for_match(text: str) -> str:
    """Normalize Devanagari Vedic text by stripping swaras, accents, punctuation, and JSV pada repetitions."""
    if not text:
        return ""
    raw = str(text)
    if "|" in raw:
        parts = [p.strip() for p in raw.split("|", 1)]
        p0 = _strip_and_collapse(parts[0])
        p1 = _strip_and_collapse(parts[1])
        if p0 and p1:
            n = min(len(p0), len(p1), 15)
            if n >= 5 and difflib.SequenceMatcher(None, p0[:n], p1[:n]).ratio() >= 0.72:
                return p1
    return _strip_and_collapse(raw)


def normalize_meta_for_compare(meta: str) -> str:
    """Normalize Rishi/Devata/Chandas string for comparison."""
    s = re.sub(r"[।॥\s\.,;\(\)\[\]\-]+", " ", str(meta or "")).strip()
    s = s.replace("ः", "").replace("ं", "म")
    return s


def trigrams(s: str) -> set:
    if len(s) < 3:
        return {s} if s else set()
    return {s[i:i + 3] for i in range(len(s) - 2)}


def load_pools():
    """Load JSV AST + JSV Excel pools separately from KSV Excel pools."""
    jsv_refs = []
    jsv_exact = {}
    jsv_by_key = {}
    ksv_refs = []
    ksv_exact = {}

    ast_sources = [
        ("Samhita", ROOT_DIR / "data" / "corpora" / "samhita" / "02_ast" / "Samhita_ast.json"),
        ("Aaranam", ROOT_DIR / "data" / "corpora" / "aaranam" / "02_ast" / "Aaranam_ast.json"),
        ("Purvarchikam", ROOT_DIR / "data" / "corpora" / "Rik" / "02_ast" / "Purvarchikam_out.json"),
    ]
    for src_name, path in ast_sources:
        if not path.exists():
            continue
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        for ss in (data.get("supersection") or data.get("supersections") or {}).values():
            if not isinstance(ss, dict):
                continue
            for sec in ss.get("sections", {}).values():
                if not isinstance(sec, dict):
                    continue
                for sub in sec.get("subsections", {}).values():
                    rt = sub.get("rik_text", "")
                    rm = sub.get("rik_metadata", "").strip()
                    if rt and rm:
                        norm = normalize_rik_for_match(rt)
                        if norm and norm not in jsv_exact:
                            pref = norm[:35]
                            entry = (norm, pref, trigrams(pref), rm, src_name, rt[:80])
                            jsv_refs.append(entry)
                            jsv_exact[norm] = entry

    # Load JSV-side reconciled metadata (row[5] Rik_Metadata) from Samhita & Aaranam Excels
    jsv_excel_sources = [
        ("JSV_Samhita_Excel", ROOT_DIR / "data" / "corpora" / "samhita" / "03_reconciliation" / "Rik Reconciliation table (JSV-KSV).xlsx"),
        ("JSV_Aaranam_Excel", ROOT_DIR / "data" / "corpora" / "aaranam" / "03_reconciliation" / "Rik Reconciliation table (JSV-KSV) - Aaranam_latest.xlsx"),
    ]
    for src_name, xpath in jsv_excel_sources:
        if not xpath.exists():
            continue
        wb = openpyxl.load_workbook(xpath, read_only=True, data_only=True)
        ws = wb.active
        empty_streak = 0
        for row in ws.iter_rows(min_row=3, values_only=True):
            if not row or len(row) < 6 or not row[4]:
                empty_streak += 1
                if empty_streak >= 25:
                    break
                continue
            empty_streak = 0
            raw_meta = str(row[5] or "").strip().strip("।").strip()
            if raw_meta and raw_meta.lower() not in ("null", "none"):
                patha = str(row[1] or "").strip()
                khanda = str(row[2] or "").strip()
                rik_id = str(row[3] or "").strip()
                if patha and khanda and rik_id:
                    jsv_by_key[(patha, khanda, rik_id)] = (raw_meta, src_name)
                raw_txt = str(row[4])
                norm = normalize_rik_for_match(raw_txt)
                if norm and norm not in jsv_exact:
                    pref = norm[:35]
                    entry = (norm, pref, trigrams(pref), raw_meta, src_name, raw_txt[:80])
                    jsv_refs.append(entry)
                    jsv_exact[norm] = entry
        wb.close()

    # (source_name, path, txt_col, rishi_col, chandas_col, devata_col)
    excel_sources = [
        ("KSV_Purva", ROOT_DIR / "data" / "corpora" / "samhita" / "03_reconciliation" / "Rik Reconciliation table (JSV-KSV).xlsx", 6, 8, 9, 10),
        ("KSV_Aaranam", ROOT_DIR / "data" / "corpora" / "aaranam" / "03_reconciliation" / "Rik Reconciliation table (JSV-KSV) - Aaranam_latest.xlsx", 6, 8, 9, 10),
        ("KSV_Uttara", ROOT_DIR / "data" / "reference_docs" / "Rik Reconciliation table - Uttararchikam (JSV-KSV).xlsx", 5, 7, 8, 9),
    ]
    for src_name, xpath, txt_col, rishi_col, chandas_col, devata_col in excel_sources:
        if not xpath.exists():
            continue
        wb = openpyxl.load_workbook(xpath, read_only=True, data_only=True)
        ws = wb.active
        empty_streak = 0
        for row in ws.iter_rows(min_row=3, values_only=True):
            if not row or len(row) <= devata_col or not row[txt_col]:
                empty_streak += 1
                if empty_streak >= 25:
                    break
                continue
            empty_streak = 0
            rishi = str(row[rishi_col] or "").strip()
            chandas = str(row[chandas_col] or "").strip()
            devata = str(row[devata_col] or "").strip()
            meta = " ".join(x for x in (rishi, devata, chandas) if x)
            if meta:
                raw_txt = str(row[txt_col])
                norm = normalize_rik_for_match(raw_txt)
                if norm and norm not in ksv_exact:
                    pref = norm[:35]
                    entry = (norm, pref, trigrams(pref), meta, src_name, raw_txt[:80])
                    ksv_refs.append(entry)
                    ksv_exact[norm] = entry
        wb.close()

    return jsv_refs, jsv_exact, jsv_by_key, ksv_refs, ksv_exact


def find_best_match(rik_text: str, refs, exact_map):
    """Return (meta, score, source_label, sample_text) for best match in pool."""
    norm = normalize_rik_for_match(rik_text)
    if not norm:
        return "", 0.0, "", ""
    if norm in exact_map:
        _, _, _, meta, src, sample = exact_map[norm]
        return meta, 1.0, src, sample

    n_pref = norm[:35]
    n_tri = trigrams(n_pref)
    sm = difflib.SequenceMatcher(None, n_pref, "")
    best_score = 0.0
    best_meta = ""
    best_src = ""
    best_sample = ""

    for _, ref_pref, ref_tri, meta, src, sample in refs:
        if len(n_pref) >= 6 and len(ref_pref) >= 6:
            if len(n_tri & ref_tri) < 3:
                continue
        sm.set_seq2(ref_pref)
        if sm.real_quick_ratio() <= best_score or sm.quick_ratio() <= best_score:
            continue
        score = sm.ratio()
        if score > best_score:
            best_score = score
            best_meta = meta
            best_src = src
            best_sample = sample
        if best_score >= 0.95:
            break

    return best_meta, best_score, best_src, best_sample


def extract_embedded_metadata(supersections: dict) -> int:
    """Move leading ।।...।। metadata stuck in rik_text into rik_metadata."""
    fixed = 0
    for ss in supersections.values():
        if not isinstance(ss, dict):
            continue
        for sec in ss.get("sections", {}).values():
            if not isinstance(sec, dict):
                continue
            for sub in sec.get("subsections", {}).values():
                if sub.get("rik_metadata", "").strip():
                    continue
                rt = sub.get("rik_text", "")
                m = re.match(r"^\s*((?:।।[^।]+।।\s*)+)(.*)$", rt, flags=re.DOTALL)
                if m:
                    meta_block = re.sub(r"।।", " ", m.group(1)).strip()
                    meta_block = re.sub(r"\s+", " ", meta_block)
                    rest = m.group(2).strip()
                    if meta_block and rest:
                        sub["rik_metadata"] = meta_block
                        sub["rik_text"] = rest
                        fixed += 1
    return fixed


def load_manual_overrides() -> dict:
    """Load manually approved RDC overrides from Rik_RDC_Manual_Overrides.csv."""
    path = ROOT_DIR / "data" / "corpora" / "Rik" / "03_reconciliation" / "Rik_RDC_Manual_Overrides.csv"
    overrides = {}
    if not path.exists():
        return overrides
    with open(path, encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            if (row.get("Status") or "").strip().lower() == "ok":
                key = (
                    (row.get("Archikam") or "").strip(),
                    (row.get("Section") or "").strip(),
                    str(row.get("Rik_ID") or "").strip(),
                )
                meta = (row.get("Approved_Metadata") or "").strip()
                if meta:
                    overrides[key] = meta
    return overrides


def process_archikam(supersections: dict, archikam_name: str, enrich_refs, enrich_exact, ksv_refs, ksv_exact, jsv_by_key=None, manual_overrides=None, threshold: float = 0.78, check_mismatches: bool = False):
    """Enrich missing rik_metadata and collect mismatch/unmatched rows."""
    total = 0
    already = 0
    enriched = 0
    cross_mismatches = []
    low_conf = []
    unmatched = []

    for ss_k, ss in supersections.items():
        if not isinstance(ss, dict):
            continue
        ss_title = ss.get("supersection_title", ss_k)
        for sec_k, sec in ss.get("sections", {}).items():
            if not isinstance(sec, dict):
                continue
            sec_title = sec.get("section_title", sec_k)
            for sub_k, sub in sec.get("subsections", {}).items():
                total += 1
                rik_id = sub.get("rik_id", sub_k)
                rik_text = sub.get("rik_text", "")
                existing = sub.get("rik_metadata", "").strip()

                if existing:
                    already += 1
                    if check_mismatches:
                        # Optional: check against KSV pool for cross-source mismatch
                        k_meta, k_score, k_src, k_sample = find_best_match(rik_text, ksv_refs, ksv_exact)
                        if k_score >= 0.85 and k_meta:
                            if normalize_meta_for_compare(existing) != normalize_meta_for_compare(k_meta):
                                cross_mismatches.append({
                                    "Archikam": archikam_name,
                                    "Supersection": ss_title,
                                    "Section": sec_title,
                                    "Rik_ID": rik_id,
                                    "Category": "CROSS_SOURCE_MISMATCH",
                                    "Score": f"{k_score:.2f}",
                                    "Current_JSV_Metadata": existing,
                                    "Reference_Metadata": k_meta,
                                    "Reference_Source": k_src,
                                    "Rik_Snippet": rik_text[:70].replace("\n", " "),
                                    "Reference_Rik_Snippet": (k_sample or "").replace("\n", " "),
                                })
                    continue

                if not existing and manual_overrides:
                    ov_key = (archikam_name, sec_title.strip(), str(rik_id).strip())
                    if ov_key in manual_overrides:
                        sub["rik_metadata"] = manual_overrides[ov_key]
                        enriched += 1
                        continue

                if not existing and jsv_by_key:
                    key = (ss_title.strip(), sec_title.strip(), str(rik_id).strip())
                    if key in jsv_by_key:
                        meta, src = jsv_by_key[key]
                        sub["rik_metadata"] = meta
                        enriched += 1
                        continue

                meta, score, src, ref_sample = find_best_match(rik_text, enrich_refs, enrich_exact)
                if score >= threshold and meta:
                    sub["rik_metadata"] = meta
                    enriched += 1
                    if score < 0.88:
                        low_conf.append({
                            "Archikam": archikam_name,
                            "Supersection": ss_title,
                            "Section": sec_title,
                            "Rik_ID": rik_id,
                            "Category": "LOW_CONFIDENCE_ENRICHED",
                            "Score": f"{score:.2f}",
                            "Current_JSV_Metadata": "",
                            "Reference_Metadata": meta,
                            "Reference_Source": src,
                            "Rik_Snippet": rik_text[:70].replace("\n", " "),
                            "Reference_Rik_Snippet": (ref_sample or "").replace("\n", " "),
                        })
                else:
                    unmatched.append({
                        "Archikam": archikam_name,
                        "Supersection": ss_title,
                        "Section": sec_title,
                        "Rik_ID": rik_id,
                        "Category": "UNMATCHED_MISSING",
                        "Score": f"{score:.2f}",
                        "Current_JSV_Metadata": "",
                        "Reference_Metadata": meta if meta else "(none)",
                        "Reference_Source": src if src else "(none)",
                        "Rik_Snippet": rik_text[:70].replace("\n", " "),
                        "Reference_Rik_Snippet": (ref_sample or "").replace("\n", " ") if ref_sample else "(none)",
                    })

    print(f"[RDC] {archikam_name}: total={total}, existing={already}, enriched={enriched}, "
          f"covered={already + enriched}/{total}, cross_mismatches={len(cross_mismatches)}, "
          f"low_conf={len(low_conf)}, unmatched={len(unmatched)}")
    return {
        "total": total,
        "existing": already,
        "enriched": enriched,
        "cross_mismatches": cross_mismatches,
        "low_conf": low_conf,
        "unmatched": unmatched,
    }


def write_mismatch_reports(p_res: dict, u_res: dict):
    reports_dir = ROOT_DIR / "data" / "corpora" / "Rik" / "06_reports"
    reports_dir.mkdir(parents=True, exist_ok=True)

    all_rows = (
        p_res["cross_mismatches"] + u_res["cross_mismatches"]
        + p_res["unmatched"] + u_res["unmatched"]
        + p_res["low_conf"] + u_res["low_conf"]
    )

    csv_path = reports_dir / "Rik_RDC_Mismatch_Report.csv"
    fieldnames = [
        "Archikam", "Supersection", "Section", "Rik_ID", "Category",
        "Score", "Current_JSV_Metadata", "Reference_Metadata", "Reference_Source",
        "Rik_Snippet", "Reference_Rik_Snippet",
    ]
    with open(csv_path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(all_rows)

    xlsx_path = reports_dir / "Rik_RDC_Mismatch_Report.xlsx"
    wb_out = openpyxl.Workbook()
    ws_out = wb_out.active
    ws_out.title = "RDC_Report"
    ws_out.append(fieldnames)
    for r in all_rows:
        ws_out.append([r.get(col, "") for col in fieldnames])
    wb_out.save(xlsx_path)

    md_path = reports_dir / "Rik_RDC_Mismatch_Report.md"
    tot_all = p_res["total"] + u_res["total"]
    cov_all = p_res["existing"] + p_res["enriched"] + u_res["existing"] + u_res["enriched"]
    cross_all = p_res["cross_mismatches"] + u_res["cross_mismatches"]
    unmatched_all = p_res["unmatched"] + u_res["unmatched"]
    low_all = p_res["low_conf"] + u_res["low_conf"]

    lines = [
        "# Rishi, Devata & Chandas (RDC) Mismatch & Coverage Report",
        "",
        "Generated by `scripts/build_rik_archikam_book.py` across **Purvarchikam** and **Uttararchikam**.",
        "",
        "## 1. Summary",
        "",
        "| Corpus | Total Riks | Existing JSV RDC | Enriched RDC | Covered | Unmatched (Missing) | Cross-Source Mismatches | Low-Confidence (< 0.88) |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
        f"| Purvarchikam | {p_res['total']} | {p_res['existing']} | {p_res['enriched']} | {p_res['existing']+p_res['enriched']} | {len(p_res['unmatched'])} | {len(p_res['cross_mismatches'])} | {len(p_res['low_conf'])} |",
        f"| Uttararchikam | {u_res['total']} | {u_res['existing']} | {u_res['enriched']} | {u_res['existing']+u_res['enriched']} | {len(u_res['unmatched'])} | {len(u_res['cross_mismatches'])} | {len(u_res['low_conf'])} |",
        f"| **Total** | **{tot_all}** | **{p_res['existing']+u_res['existing']}** | **{p_res['enriched']+u_res['enriched']}** | **{cov_all}** | **{len(unmatched_all)}** | **{len(cross_all)}** | **{len(low_all)}** |",
        "",
        f"Full machine-readable table: [`Rik_RDC_Mismatch_Report.csv`](./Rik_RDC_Mismatch_Report.csv)",
        "",
        "## 2. Cross-Source Metadata Mismatches (Existing JSV vs. KSV Reconciliation Table)",
        "",
        f"Total: **{len(cross_all)}** entries where JSV `rik_metadata` differs from the matched KSV Reconciliation entry (often minor spelling/sandhi variants or alternate Rishi/Chandas traditions).",
        "",
        "| Archikam | Section | Rik ID | Sim | Current JSV Metadata | KSV Reference Metadata | Source | JSV Rik Snippet | Reference Rik Snippet |",
        "|---|---|---:|---:|---|---|---|---|---|",
    ]
    for r in cross_all:
        lines.append(
            f"| {r['Archikam']} | {r['Section']} | {r['Rik_ID']} | {r['Score']} | "
            f"{r['Current_JSV_Metadata']} | {r['Reference_Metadata']} | {r['Reference_Source']} | "
            f"{r['Rik_Snippet']} | {r['Reference_Rik_Snippet']} |"
        )

    lines.extend([
        "",
        "## 3. Unmatched Riks (Missing Rishi, Devata, Chandas)",
        "",
        f"Total: **{len(unmatched_all)}** entries below the `0.78` similarity threshold.",
        "",
        "| Archikam | Supersection | Section | Rik ID | Best Sim | Best Candidate | Rik Snippet | Reference Rik Snippet |",
        "|---|---|---|---:|---:|---|---|---|",
    ])
    for r in unmatched_all:
        lines.append(
            f"| {r['Archikam']} | {r['Supersection']} | {r['Section']} | {r['Rik_ID']} | "
            f"{r['Score']} | {r['Reference_Metadata']} | {r['Rik_Snippet']} | {r['Reference_Rik_Snippet']} |"
        )

    lines.extend([
        "",
        "## 4. Low-Confidence Enriched Riks (0.78 <= Similarity < 0.88)",
        "",
        f"Total: **{len(low_all)}** entries enriched via fuzzy match that may benefit from manual verification.",
        "",
        "| Archikam | Section | Rik ID | Sim | Assigned Metadata | Source | Rik Snippet | Reference Rik Snippet |",
        "|---|---|---:|---:|---|---|---|---|",
    ])
    for r in low_all:
        lines.append(
            f"| {r['Archikam']} | {r['Section']} | {r['Rik_ID']} | {r['Score']} | "
            f"{r['Reference_Metadata']} | {r['Reference_Source']} | {r['Rik_Snippet']} | {r['Reference_Rik_Snippet']} |"
        )

    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    print(f"[REPORT] Wrote {md_path.relative_to(ROOT_DIR)}, {csv_path.relative_to(ROOT_DIR)}, and {xlsx_path.relative_to(ROOT_DIR)}")
    return md_path, csv_path


def build_combined_ast(check_mismatches: bool = False) -> Path:
    purva_path = ROOT_DIR / "data" / "corpora" / "Rik" / "02_ast" / "Purvarchikam_out.json"
    uttara_path = ROOT_DIR / "data" / "corpora" / "Rik" / "02_ast" / "Uttararchikam_out.json"
    out_path = ROOT_DIR / "data" / "corpora" / "Rik" / "02_ast" / "Purvarchikam_Uttararchikam_ast.json"

    with open(purva_path, encoding="utf-8") as f:
        purva = json.load(f)
    with open(uttara_path, encoding="utf-8") as f:
        uttara = json.load(f)

    print("[1/3] Loading reference Rishi/Devata/Chandas sources...")
    jsv_refs, jsv_exact, jsv_by_key, ksv_refs, ksv_exact = load_pools()
    combined_refs = jsv_refs + ksv_refs
    combined_exact = {**ksv_exact, **jsv_exact}  # JSV takes precedence on exact match
    manual_overrides = load_manual_overrides()
    print(f"      Loaded {len(jsv_refs)} JSV refs + {len(ksv_refs)} KSV refs ({len(jsv_by_key)} keyed Excel rows, {len(manual_overrides)} manual Ok overrides).")

    p_ss = copy.deepcopy(purva.get("supersection", {}))
    u_ss = copy.deepcopy(uttara.get("supersection", {}))
    fixed_embedded = extract_embedded_metadata(p_ss)
    if fixed_embedded:
        print(f"      Extracted {fixed_embedded} embedded ।।...।। metadata headers from Purvarchikam rik_text.")

    print("[2/3] Enriching missing Rishi, Devata, and Chandas metadata...")
    # Purvarchikam uses strictly JSV reconciled sources (Samhita + Aaranam Excels & ASTs)
    p_res = process_archikam(p_ss, "Purvarchikam", jsv_refs, jsv_exact, ksv_refs, ksv_exact, jsv_by_key=jsv_by_key, manual_overrides=manual_overrides, check_mismatches=check_mismatches)
    # Uttararchikam uses fuzzy matching across JSV + KSV pools
    u_res = process_archikam(u_ss, "Uttararchikam", combined_refs, combined_exact, ksv_refs, ksv_exact, manual_overrides=manual_overrides, check_mismatches=check_mismatches)
    write_mismatch_reports(p_res, u_res)

    def ss_sort_key(k):
        parts = k.split("_")
        return int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 999

    combined_ss = {}
    idx = 0
    for k in sorted(p_ss.keys(), key=ss_sort_key):
        idx += 1
        combined_ss[f"supersection_{idx}"] = p_ss[k]
    for k in sorted(u_ss.keys(), key=ss_sort_key):
        idx += 1
        combined_ss[f"supersection_{idx}"] = u_ss[k]

    v_p = purva.get("meta", {}).get("version", "3.60")
    v_u = uttara.get("meta", {}).get("version", "3.60")
    combined = {
        "meta": {
            "version": v_p if v_p == v_u else f"{v_p}+{v_u}",
            "generated_at": uttara.get("meta", {}).get("generated_at", ""),
            "title": "जैमिनीयसामवेदः — ऋक् – पूर्वार्चिकम् उत्तरार्चिकम् च",
            "description": "Combined Purvarchikam and Uttararchikam Rik Samhita with Rishi, Devata, and Chandas",
        },
        "supersection": combined_ss,
        "closing_mantras": uttara.get("closing_mantras") or purva.get("closing_mantras") or [],
    }

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(combined, f, ensure_ascii=False, indent=4)
    print(f"[3/3] Wrote combined AST: {out_path.relative_to(ROOT_DIR)}")
    return out_path


def compile_edition(ast_path: Path, color_mode: str = "color", book: bool = True, flow: bool = False, include_preface: bool = True, preface_lang: str = "en") -> int:
    render_script = str(ROOT_DIR / "src" / "render.py")
    out_dir = ROOT_DIR / "data" / "corpora" / "Rik" / "05_renders"
    parts = ["Purvarchikam_Uttararchikam"]
    if book:
        parts.append("book")
    if flow:
        parts.append("flow")
    if color_mode == "bw":
        parts.append("bw")
    base_name = "_".join(parts)

    cmd = [
        sys.executable, "-X", "utf8",
        render_script,
        str(ast_path),
        "--type", "purvarchikam",
        "--output-mode", "separate",
        "--rik-only",
        "--title", "जैमिनीयसामवेदः — ऋक् – पूर्वार्चिकम् उत्तरार्चिकम् च",
        "--pdf-color-mode", color_mode,
        "--pdf-only",
        "--output-dir", str(out_dir),
        "-o", base_name,
    ]
    if book:
        cmd.append("--book-print")
    if flow:
        cmd.append("--flow")
    if include_preface:
        cmd.extend(["--include-preface", "--preface-lang", preface_lang])

    layout_label = "Book" if book else "A4"
    if flow:
        layout_label += " Flow"
    print(f"\n[>>>] Compiling {layout_label} PDF ({base_name}, mode={color_mode})...")
    res = subprocess.run(cmd, cwd=str(ROOT_DIR))
    if res.returncode != 0:
        print(f"[ERROR] render.py failed for {base_name} (exit code {res.returncode})")
        return res.returncode

    pdf_dir = out_dir / "pdf"
    gen_pdf = pdf_dir / f"{base_name}_Rik_Devanagari.pdf"
    prev_pdf = pdf_dir / f"{base_name}_Rik_Devanagari_preview.pdf"
    if prev_pdf.exists() and (not gen_pdf.exists() or prev_pdf.stat().st_mtime > gen_pdf.stat().st_mtime):
        try:
            shutil.copyfile(prev_pdf, gen_pdf)
        except Exception as e:
            print(f"[INFO] Could not overwrite {gen_pdf.name}: {e}")

    final_pdf = gen_pdf if gen_pdf.exists() else prev_pdf
    if final_pdf.exists():
        print(f"[SUCCESS] Generated: {final_pdf.relative_to(ROOT_DIR)} ({final_pdf.stat().st_size:,} bytes)")
        return 0
    print(f"[ERROR] Expected PDF not found: {gen_pdf}")
    return 1


def main():
    parser = argparse.ArgumentParser(description="Build combined Purvarchikam + Uttararchikam Rik Book & A4 Flow PDFs with Rishi, Devata, Chandas.")
    parser.add_argument("--ast-only", action="store_true", help="Only build the enriched combined AST JSON and mismatch report.")
    parser.add_argument("--bw", action="store_true", help="Compile Black & White edition(s) only.")
    parser.add_argument("--color", action="store_true", help="Compile Color edition(s) only.")
    parser.add_argument("--book", action="store_true", help="Compile Book edition(s) only (180x228mm).")
    parser.add_argument("--a4-flow", action="store_true", help="Compile A4 Flow edition(s) only.")
    parser.add_argument("--no-preface", action="store_true", help="Omit frontmatter Preface and backmatter Bibliography.")
    parser.add_argument("--preface-lang", choices=["en", "hi"], default="en", help="Language for Preface & Bibliography (default: en).")
    parser.add_argument("--check-mismatches", action="store_true", help="Also run KSV cross-source mismatch comparison on already-assigned JSV entries.")
    args = parser.parse_args()

    ast_path = build_combined_ast(check_mismatches=args.check_mismatches)
    if args.ast_only:
        return 0

    if args.bw and not args.color:
        modes = ["bw"]
    elif args.color and not args.bw:
        modes = ["color"]
    else:
        modes = ["color", "bw"]

    if args.book and not args.a4_flow:
        layouts = [(True, False)]
    elif args.a4_flow and not args.book:
        layouts = [(False, True)]
    else:
        layouts = [(True, False), (False, True)]

    for is_book, is_flow in layouts:
        for m in modes:
            rc = compile_edition(ast_path, color_mode=m, book=is_book, flow=is_flow, include_preface=not args.no_preface, preface_lang=args.preface_lang)
            if rc != 0:
                return rc
    return 0


if __name__ == "__main__":
    sys.exit(main())
