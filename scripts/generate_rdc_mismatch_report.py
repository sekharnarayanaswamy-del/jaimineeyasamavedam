#!/usr/bin/env python3
"""
Generate Rishi, Devata, Chandas (RDC) Mismatch & Coverage Report
----------------------------------------------------------------
Audits Purvarchikam_out.json and Uttararchikam_out.json against:
- Samhita_ast.json & Aaranam_ast.json
- Rik Reconciliation table (JSV-KSV).xlsx
- Rik Reconciliation table - Uttararchikam (JSV-KSV).xlsx

Produces:
- data/corpora/Rik/06_reports/Rik_RDC_Mismatch_Report.md
- data/corpora/Rik/06_reports/Rik_RDC_Mismatch_Report.csv
"""

import csv
import difflib
import json
import re
import sys
from pathlib import Path

import openpyxl

ROOT_DIR = Path(__file__).resolve().parent.parent


def norm_c(s: str) -> str:
    if not s:
        return ""
    s = re.sub(r"\([^)]*\)", "", str(s))
    s = re.sub(r"[\ue000-\uf8ff\u0951-\u0954\u1cd0-\u1cff\ua8e0-\ua8ff]", "", s)
    s = re.sub(r"ॐ|ओ३म्|ओम्", "", s)
    s = re.sub(r"[।॥\d०-९\s\.,;\-\u200c\u200d]", "", s)
    for a, b in [
        ("आ", "अ"), ("ा", ""),
        ("ई", "इ"), ("ी", "ि"),
        ("ऊ", "उ"), ("ू", "ु"),
        ("ऐ", "ए"), ("ै", "े"),
        ("औ", "ओ"), ("ौ", "ो"),
        ("ः", ""), ("ं", ""), ("ँ", ""), ("्", ""),
    ]:
        s = s.replace(a, b)
    return s


def norm_meta(m: str) -> str:
    m = re.sub(r"[।॥\s]+", " ", str(m or "")).strip()
    return m


def load_ksv_tables():
    """Load KSV Excel reconciliation tables separately for cross-checking."""
    ksv_refs = []
    for src_name, rel_path in [
        ("KSV_Purva", "data/corpora/samhita/03_reconciliation/Rik Reconciliation table (JSV-KSV).xlsx"),
        ("KSV_Uttara", "data/reference_docs/Rik Reconciliation table - Uttararchikam (JSV-KSV).xlsx"),
    ]:
        p = ROOT_DIR / rel_path
        if not p.exists():
            continue
        wb = openpyxl.load_workbook(p, read_only=True, data_only=True)
        ws = wb.active
        empty_streak = 0
        for row in ws.iter_rows(min_row=3, values_only=True):
            if not row or len(row) < 10 or not row[5]:
                empty_streak += 1
                if empty_streak >= 25:
                    break
                continue
            empty_streak = 0
            rik_num = row[0]
            rishi = str(row[7] or "").strip()
            chandas = str(row[8] or "").strip()
            devata = str(row[9] or "").strip()
            meta = " ".join(x for x in (rishi, devata, chandas) if x)
            if meta:
                ksv_refs.append({
                    "source": src_name,
                    "ksv_id": rik_num,
                    "norm": norm_c(str(row[5])),
                    "raw_text": str(row[5])[:80],
                    "meta": meta,
                    "rishi": rishi,
                    "devata": devata,
                    "chandas": chandas,
                })
        wb.close()
    return ksv_refs


def load_jsv_ast_refs():
    refs = []
    for src_name, rel_path in [
        ("Samhita", "data/corpora/samhita/02_ast/Samhita_ast.json"),
        ("Aaranam", "data/corpora/aaranam/02_ast/Aaranam_ast.json"),
        ("Purvarchikam", "data/corpora/Rik/02_ast/Purvarchikam_out.json"),
    ]:
        p = ROOT_DIR / rel_path
        if not p.exists():
            continue
        with open(p, encoding="utf-8") as f:
            d = json.load(f)
        for ss in d.get("supersection", {}).values():
            for sec in ss.get("sections", {}).values():
                if not isinstance(sec, dict):
                    continue
                for sub in sec.get("subsections", {}).values():
                    rt = sub.get("rik_text", "")
                    rm = sub.get("rik_metadata", "").strip()
                    if rt and rm:
                        refs.append({
                            "source": src_name,
                            "ksv_id": "",
                            "norm": norm_c(rt),
                            "raw_text": rt[:80],
                            "meta": rm,
                        })
    return refs


def best_match(norm_text: str, pool: list):
    if not norm_text:
        return None, 0.0
    n_pref = norm_text[:35]
    sm = difflib.SequenceMatcher(None, n_pref, "")
    best_item = None
    best_score = 0.0
    for item in pool:
        rn = item["norm"]
        if rn == norm_text:
            return item, 1.0
        sm.set_seq2(rn[:35])
        if sm.real_quick_ratio() <= best_score or sm.quick_ratio() <= best_score:
            continue
        score = sm.ratio()
        if score > best_score:
            best_score = score
            best_item = item
        if best_score >= 0.96:
            break
    return best_item, best_score


def main():
    purva_path = ROOT_DIR / "data" / "corpora" / "Rik" / "02_ast" / "Purvarchikam_out.json"
    uttara_path = ROOT_DIR / "data" / "corpora" / "Rik" / "02_ast" / "Uttararchikam_out.json"
    report_dir = ROOT_DIR / "data" / "corpora" / "Rik" / "06_reports"
    report_dir.mkdir(parents=True, exist_ok=True)

    with open(purva_path, encoding="utf-8") as f:
        purva = json.load(f)
    with open(uttara_path, encoding="utf-8") as f:
        uttara = json.load(f)

    ksv_refs = load_ksv_tables()
    jsv_refs = load_jsv_ast_refs()

    # Deduplicated combined pool for enrichment/unmatched check
    seen_norms = set()
    all_refs = []
    for item in jsv_refs + ksv_refs:
        if item["norm"] and item["norm"] not in seen_norms:
            seen_norms.add(item["norm"])
            all_refs.append(item)

    cross_mismatches = []
    unmatched = []
    low_conf = []

    def inspect_corpus(corpus_name: str, data: dict):
        total = 0
        existing_cnt = 0
        enriched_cnt = 0
        for ss_key, ss in data.get("supersection", {}).items():
            ss_title = ss.get("supersection_title", ss_key)
            for sec_key, sec in ss.get("sections", {}).items():
                if not isinstance(sec, dict):
                    continue
                sec_title = sec.get("section_title", sec_key)
                for sub_key, sub in sec.get("subsections", {}).items():
                    total += 1
                    rik_id = sub.get("rik_id", "")
                    rt = sub.get("rik_text", "")
                    existing = sub.get("rik_metadata", "").strip()
                    n = norm_c(rt)

                    if existing:
                        existing_cnt += 1
                        # Cross-check against KSV tables
                        ksv_item, ksv_score = best_match(n, ksv_refs)
                        if ksv_item and ksv_score >= 0.85:
                            m_jsv = norm_meta(existing)
                            m_ksv = norm_meta(ksv_item["meta"])
                            if norm_c(m_jsv) != norm_c(m_ksv):
                                # Check if character-level similarity of metadata is < 0.85 (substantive difference)
                                meta_sim = difflib.SequenceMatcher(None, m_jsv, m_ksv).ratio()
                                if meta_sim < 0.90:
                                    cross_mismatches.append({
                                        "corpus": corpus_name,
                                        "supersection": ss_title,
                                        "section": sec_title,
                                        "rik_id": rik_id,
                                        "rik_preview": rt[:65].replace("\n", " "),
                                        "jsv_metadata": m_jsv,
                                        "ksv_metadata": m_ksv,
                                        "ksv_ref": f"{ksv_item['source']}#{ksv_item['ksv_id']}",
                                        "text_score": round(ksv_score, 2),
                                        "meta_sim": round(meta_sim, 2),
                                    })
                    else:
                        item, score = best_match(n, all_refs)
                        if item and score >= 0.78:
                            enriched_cnt += 1
                            if score < 0.88:
                                low_conf.append({
                                    "corpus": corpus_name,
                                    "supersection": ss_title,
                                    "section": sec_title,
                                    "rik_id": rik_id,
                                    "rik_preview": rt[:65].replace("\n", " "),
                                    "matched_metadata": item["meta"],
                                    "source": f"{item['source']}#{item['ksv_id']}" if item["ksv_id"] else item["source"],
                                    "score": round(score, 2),
                                })
                        else:
                            unmatched.append({
                                "corpus": corpus_name,
                                "supersection": ss_title,
                                "section": sec_title,
                                "rik_id": rik_id,
                                "rik_preview": rt[:65].replace("\n", " "),
                                "best_candidate": item["meta"] if item else "",
                                "best_source": f"{item['source']}#{item['ksv_id']}" if (item and item["ksv_id"]) else (item["source"] if item else ""),
                                "best_score": round(score, 2),
                            })
        return total, existing_cnt, enriched_cnt

    p_stats = inspect_corpus("Purvarchikam", purva)
    u_stats = inspect_corpus("Uttararchikam", uttara)

    # Write CSV
    csv_path = report_dir / "Rik_RDC_Mismatch_Report.csv"
    with open(csv_path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["Category", "Corpus", "Supersection", "Section", "Rik_ID", "Rik_Preview", "JSV_Metadata", "Reference_Metadata", "Reference_Source", "Score"])
        for r in cross_mismatches:
            writer.writerow(["CROSS_MISMATCH", r["corpus"], r["supersection"], r["section"], r["rik_id"], r["rik_preview"], r["jsv_metadata"], r["ksv_metadata"], r["ksv_ref"], r["meta_sim"]])
        for r in low_conf:
            writer.writerow(["LOW_CONFIDENCE_ENRICHED", r["corpus"], r["supersection"], r["section"], r["rik_id"], r["rik_preview"], "", r["matched_metadata"], r["source"], r["score"]])
        for r in unmatched:
            writer.writerow(["UNMATCHED_MISSING", r["corpus"], r["supersection"], r["section"], r["rik_id"], r["rik_preview"], "", r["best_candidate"], r["best_source"], r["best_score"]])

    # Write Markdown
    md_path = report_dir / "Rik_RDC_Mismatch_Report.md"
    lines = [
        "# Rishi, Devata, Chandas (RDC) Mismatch & Coverage Report",
        "",
        "## 1. Coverage Summary",
        "",
        "| Corpus | Total Riks | Existing JSV RDC | Enriched from References | Unmatched (Missing RDC) | Total Covered |",
        "| :--- | ---: | ---: | ---: | ---: | ---: |",
        f"| Purvarchikam | {p_stats[0]} | {p_stats[1]} | {p_stats[2]} | {p_stats[0] - p_stats[1] - p_stats[2]} | {p_stats[1] + p_stats[2]} ({100*(p_stats[1]+p_stats[2])/p_stats[0]:.1f}%) |",
        f"| Uttararchikam | {u_stats[0]} | {u_stats[1]} | {u_stats[2]} | {u_stats[0] - u_stats[1] - u_stats[2]} | {u_stats[1] + u_stats[2]} ({100*(u_stats[1]+u_stats[2])/u_stats[0]:.1f}%) |",
        f"| **Combined Total** | **{p_stats[0]+u_stats[0]}** | **{p_stats[1]+u_stats[1]}** | **{p_stats[2]+u_stats[2]}** | **{len(unmatched)}** | **{p_stats[1]+p_stats[2]+u_stats[1]+u_stats[2]} ({100*(p_stats[1]+p_stats[2]+u_stats[1]+u_stats[2])/(p_stats[0]+u_stats[0]):.1f}%)** |",
        "",
        f"- **Cross-Source Metadata Mismatches (JSV vs KSV)**: {len(cross_mismatches)}",
        f"- **Low-Confidence Enriched Matches (0.78 ≤ score < 0.88)**: {len(low_conf)}",
        f"- **Unmatched / Missing RDC**: {len(unmatched)}",
        "",
        "Full machine-readable details: `data/corpora/Rik/06_reports/Rik_RDC_Mismatch_Report.csv`",
        "",
        "## 2. Cross-Source Metadata Mismatches (JSV vs KSV)",
        "",
        "| Corpus | Supersection | Section | Rik ID | JSV Metadata | KSV Reference Metadata | KSV Ref | Meta Sim |",
        "| :--- | :--- | :--- | ---: | :--- | :--- | :--- | ---: |",
    ]
    for r in cross_mismatches:
        lines.append(f"| {r['corpus']} | {r['supersection']} | {r['section']} | {r['rik_id']} | {r['jsv_metadata']} | {r['ksv_metadata']} | {r['ksv_ref']} | {r['meta_sim']} |")

    lines.extend([
        "",
        "## 3. Unmatched Riks (Missing Rishi, Devata, Chandas)",
        "",
        "| Corpus | Supersection | Section | Rik ID | Rik Preview | Best Candidate | Best Score |",
        "| :--- | :--- | :--- | ---: | :--- | :--- | ---: |",
    ])
    for r in unmatched:
        lines.append(f"| {r['corpus']} | {r['supersection']} | {r['section']} | {r['rik_id']} | {r['rik_preview']} | {r['best_candidate']} | {r['best_score']} |")

    lines.extend([
        "",
        "## 4. Low-Confidence Enriched Matches (0.78 ≤ score < 0.88)",
        "",
        "| Corpus | Supersection | Section | Rik ID | Matched Metadata | Source | Score |",
        "| :--- | :--- | :--- | ---: | :--- | :--- | ---: |",
    ])
    for r in low_conf:
        lines.append(f"| {r['corpus']} | {r['supersection']} | {r['section']} | {r['rik_id']} | {r['matched_metadata']} | {r['source']} | {r['score']} |")

    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    print(f"[REPORT] Cross-source mismatches : {len(cross_mismatches)}")
    print(f"[REPORT] Low-confidence enriched : {len(low_conf)}")
    print(f"[REPORT] Unmatched (missing RDC) : {len(unmatched)}")
    print(f"[REPORT] Written: {md_path.relative_to(ROOT_DIR)}")
    print(f"[REPORT] Written: {csv_path.relative_to(ROOT_DIR)}")


if __name__ == "__main__":
    main()
