import csv
import os
import re
from pathlib import Path
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parent.parent
VP_PATH = ROOT / "data/corpora/aaranam/01_input/parvas/Parva_7_Vrata_Parva_Devanagari_Unicode.txt"
PDF_PATH = Path(r"G:\My Drive\Jaimineeya Sama Veda Archive\Archives\Samavediya Arsheya Deepa -  Bhattabhāskara Ādhvarīndra.pdf")
OUT_DIR = ROOT / "data/corpora/aaranam/03_reconciliation"
OUT_CSV = OUT_DIR / "vrata_parva_arsheyadipa_witness.csv"
AD_ENTRIES_CSV = OUT_DIR / "arsheyadipa_vrata_entries_raw.csv"


def normalize_deva(s: str) -> str:
    """Consonant-skeleton normalization for matching against PDF-extracted Devanagari."""
    # Strip NULL bytes emitted by PDF font extractor for unmapped ligatures
    s = s.replace("\x00", "")
    s = re.sub(r"[\s।॥\|\-\–\(\)\d\+\.,:;/\[\]]+", "", s)
    # Remove combining marks, virama, and vowel matras that drop/shift in PDF extraction
    s = re.sub(r"[\u0901-\u0903\u093c\u093e-\u094d\u0951-\u0954\u0962\u0963\u200d\u200c]+", "", s)
    # Fold long/diphthong independent vowels
    s = s.translate(str.maketrans({"ई": "इ", "ऊ": "उ", "ऐ": "ए", "औ": "ओ", "ऋ": "र"}))
    return s


def parse_vrata_parva(path: Path):
    text = path.read_text(encoding="utf-8")
    pattern = re.compile(
        r"# Start of Rik Metadata -- (subsection_\d+) ## DO NOT EDIT\s*(.*?)\s*# End of Rik Metadata -- \1 ## DO NOT EDIT"
        r".*?# Start of Rik Text -- \1 ## DO NOT EDIT\s*(.*?)\s*# End of Rik Text -- \1 ## DO NOT EDIT"
        r".*?# Start of SubSection Title -- \1 ## DO NOT EDIT\s*(.*?)\s*# End of SubSection Title -- \1 ## DO NOT EDIT",
        re.S,
    )
    rows = []
    for sid, meta, rik, title in pattern.findall(text):
        meta_clean = re.sub(r"\s+", " ", meta).strip()
        rik_clean = re.sub(r"\(\d+\)", "", rik)
        rik_clean = re.sub(r"\s+", " ", rik_clean).strip()
        title_clean = re.sub(r"[\u200d\u200c]", "", title)
        title_clean = re.sub(r"\s+", " ", title_clean).strip()
        rows.append(
            {
                "jsv_subsection": sid,
                "jsv_title": title_clean,
                "jsv_has_rik_meta": "yes" if meta_clean else "no",
                "jsv_rik_meta": meta_clean,
                "jsv_rik_preview": rik_clean[:80],
                "_norm_title": normalize_deva(title_clean),
                "_norm_rik": normalize_deva(rik_clean[:40]),
            }
        )
    return rows


def extract_arsheyadipa_entries(pdf_path: Path, start_page: int = 34, end_page: int = 37):
    reader = PdfReader(str(pdf_path))
    entries = []
    for p_num in range(start_page, end_page + 1):
        raw = reader.pages[p_num - 1].extract_text() or ""
        # Split on entry markers like "(1) " at start of line
        blocks = re.split(r"(?m)(?=^\(\d+\)\s+)", raw)
        for blk in blocks:
            blk_clean = re.sub(r"\s+", " ", blk).strip()
            if not blk_clean:
                continue
            m_ag = re.search(r"\(\s*आ\s*\.\s*गा\s*\.\s*([\d\-–,\s]+)\)", blk_clean)
            if not m_ag:
                continue
            ag_ref = re.sub(r"\s+", "", m_ag.group(1))
            ad_type = "staubhika" if ("तौ" in blk_clean and "भक" in blk_clean) else "rc_based"
            entries.append(
                {
                    "ad_page": p_num,
                    "ad_ag_ref": ag_ref,
                    "ad_type": ad_type,
                    "ad_raw_entry": blk_clean,
                    "_norm": normalize_deva(blk_clean),
                }
            )
    return entries


def score_match(jsv_row, ad_entry):
    """Return (score, basis) between a JSV subsection and an Arsheyadipa entry."""
    score = 0
    basis = []
    t = jsv_row["_norm_title"]
    r = jsv_row["_norm_rik"]
    n = ad_entry["_norm"]

    # Check Rik opening prefix (first 6-10 normalized chars)
    if len(r) >= 6:
        for k in (10, 8, 6):
            if r[:k] in n:
                score += k * 2
                basis.append(f"rik_prefix_{k}")
                break

    # Check significant title tokens (>= 2 skeleton chars)
    raw_words = re.findall(r"[\u0900-\u097F]+", jsv_row["jsv_title"])
    for w in raw_words:
        nw = normalize_deva(w)
        if len(nw) >= 2 and nw not in ("रत", "दव", "चर", "चतवर", "तरण", "पच", "दश", "नव", "वरत", "सय", "चवरत", "वरतदव"):
            if nw[:3] in n:
                score += 4
                basis.append(f"title:{w[:8]}")

    return score, ", ".join(basis[:3]) if basis else "manual_review"


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    jsv_rows = parse_vrata_parva(VP_PATH)
    ad_entries = extract_arsheyadipa_entries(PDF_PATH, 34, 37)

    # Save raw extracted Arsheyadipa entries
    with AD_ENTRIES_CSV.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["ad_page", "ad_ag_ref", "ad_type", "ad_raw_entry"])
        w.writeheader()
        for e in ad_entries:
            w.writerow({k: e[k] for k in ["ad_page", "ad_ag_ref", "ad_type", "ad_raw_entry"]})

    # Align each JSV subsection to best-scoring Arsheyadipa entry
    witness_rows = []
    matched_count = 0
    gap_fill_count = 0
    for j in jsv_rows:
        best_e = None
        best_score = 0
        best_basis = "manual_review"
        for e in ad_entries:
            sc, basis = score_match(j, e)
            if sc > best_score:
                best_score = sc
                best_e = e
                best_basis = basis

        if best_e and best_score >= 4:
            matched_count += 1
            status = "gap_fill_candidate" if j["jsv_has_rik_meta"] == "no" else "cross_check_candidate"
            if j["jsv_has_rik_meta"] == "no":
                gap_fill_count += 1
            witness_rows.append(
                {
                    "jsv_subsection": j["jsv_subsection"],
                    "jsv_title": j["jsv_title"],
                    "jsv_has_rik_meta": j["jsv_has_rik_meta"],
                    "jsv_rik_meta": j["jsv_rik_meta"],
                    "jsv_rik_preview": j["jsv_rik_preview"],
                    "ad_ag_ref": best_e["ad_ag_ref"],
                    "ad_page": best_e["ad_page"],
                    "ad_type": best_e["ad_type"],
                    "match_basis": f"{best_basis} (score={best_score})",
                    "status": status,
                    "ad_raw_entry": best_e["ad_raw_entry"],
                }
            )
        else:
            witness_rows.append(
                {
                    "jsv_subsection": j["jsv_subsection"],
                    "jsv_title": j["jsv_title"],
                    "jsv_has_rik_meta": j["jsv_has_rik_meta"],
                    "jsv_rik_meta": j["jsv_rik_meta"],
                    "jsv_rik_preview": j["jsv_rik_preview"],
                    "ad_ag_ref": "",
                    "ad_page": "",
                    "ad_type": "unmatched",
                    "match_basis": "manual_review",
                    "status": "needs_review",
                    "ad_raw_entry": "",
                }
            )

    fields = [
        "jsv_subsection",
        "jsv_title",
        "jsv_has_rik_meta",
        "jsv_rik_meta",
        "jsv_rik_preview",
        "ad_ag_ref",
        "ad_page",
        "ad_type",
        "match_basis",
        "status",
        "ad_raw_entry",
    ]
    with OUT_CSV.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(witness_rows)

    print(f"JSV Vrata Parva subsections: {len(jsv_rows)}")
    print(f"Arsheyadipa pp.34-37 entries extracted: {len(ad_entries)}")
    print(f"Auto-matched subsections (score >= 6): {matched_count}/{len(jsv_rows)}")
    print(f"  of which gap_fill_candidate (missing JSV meta): {gap_fill_count}")
    print(f"  needs_review (manual alignment): {len(jsv_rows) - matched_count}")
    print(f"Wrote: {OUT_CSV}")
    print(f"Wrote: {AD_ENTRIES_CSV}")


if __name__ == "__main__":
    main()
