#!/usr/bin/env python3
"""
Build Sayana Bhashyam & English Meaning Dataset (data/corpora/bhashyam/sayana_bhashyam.json)

Combines:
1. JSV-KSV Reconciliation Tables (Samhita + Aaranam) for KSV mantra numbers,
   KSV Samhita text, and KSV Padapatha.
2. Kauthuma Archikam (udapaana/data) for KSV Prapathaka.Dasati.Mantra references.
3. Sayana Bhashya Sanskrit (hvram1/rigveda.sanatana.in) for RV-parallel Riks.
4. English Meanings (bhavykhatri/DharmicData Samaveda + indraai/deva.veda Rigveda).
"""

import json
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor, as_completed
from difflib import SequenceMatcher
from pathlib import Path

try:
    import openpyxl
except ImportError:
    raise SystemExit("openpyxl is required")

ROOT = Path(__file__).resolve().parents[2]
SCRATCH = ROOT / "scratch"
OUT_DIR = ROOT / "data" / "corpora" / "bhashyam"

RECON_SAMHITA = ROOT / "data" / "output" / "Rik Reconciliation table (JSV-KSV).xlsx"
RECON_AARANAM = ROOT / "data" / "output" / "Rik Reconciliation table (JSV-KSV) - Aaranam_latest.xlsx"

RV_INDEX_URL = "https://raw.githubusercontent.com/hvram1/rigveda.sanatana.in/main/public/search-index.json"
SV_ENGLISH_URL = "https://raw.githubusercontent.com/bhavykhatri/DharmicData/main/Samaveda/Samaveda.json"
KA_ARCHIKAM_URL = (
    "https://raw.githubusercontent.com/udapaana/data/main/vedic_texts/"
    "samaveda/kauthuma/vedanidhi/samhita/source/030301_%E0%A4%86%E0%A4%B0%E0%A5%8D%E0%A4%9A%E0%A4%BF%E0%A4%95%E0%A4%AE%E0%A5%8D.json"
)
DEVA_VEDA_RV_BASE = "https://raw.githubusercontent.com/indraai/deva.veda/master/data/rigveda/books"

DEVA_TO_ASCII = str.maketrans("०१२३४५६७८९", "0123456789")
ROMAN = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6}


def curl_download(url: str, dest: Path | None = None) -> str:
    cmd = ["curl.exe", "-s", "-L", "-A", "JSV-Research/1.0"]
    if dest is not None:
        dest.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(cmd + ["-o", str(dest), url], check=True)
        return dest.read_text(encoding="utf-8", errors="replace")
    res = subprocess.run(cmd + [url], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return res.stdout


def clean_ksv_pua(text: str) -> str:
    if not text:
        return ""
    s = str(text)
    s = s.replace("\uf130", "ः").replace("\uf152", "ं")
    s = re.sub(r"[\uf000-\uf8ff]", "", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def norm_skt(s: str) -> str:
    if not s:
        return ""
    s = s.replace("\uf152", "ं").replace("\uf130", "ः")
    s = re.sub(r"[\uf000-\uf8ff]", "", s)
    s = s.replace("ओ३म्", "").replace("ॐ", "")
    s = re.sub(r"[\u0951-\u0954\u1cd0-\u1cff\u0964\u0965\u0966-\u096f0-9\|।॥\-\s\{\}]", "", s)
    s = re.sub(r"[ंँङ्ञणनम]", "ं", s)
    s = s.replace("ः", "").replace("ऽ", "").replace("ळ", "ड").replace("ऴ", "ढ")
    return s


def load_unique_ksv_from_excels() -> dict[int, dict]:
    ksv_map: dict[int, dict] = {}
    for path in (RECON_SAMHITA, RECON_AARANAM):
        wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
        ws = wb.active
        for row in ws.iter_rows(min_row=3, values_only=True):
            if not row or row[0] is None:
                continue
            if len(row) > 3 and str(row[3]).strip().lower() == "null":
                continue
            raw_ksv = str(row[6] or "").strip() if len(row) > 6 else ""
            raw_pada = str(row[7] or "").strip() if len(row) > 7 else ""
            m = re.search(r"[॥\|]\s*([०-९\d]+)\s*(?:-\s*\d+)?\s*$", raw_ksv)
            if not m:
                continue
            ksv_num = int(m.group(1).translate(DEVA_TO_ASCII))
            if ksv_num not in ksv_map:
                ksv_map[ksv_num] = {
                    "ksv_num": ksv_num,
                    "ksv_samhita": clean_ksv_pua(raw_ksv),
                    "ksv_padapatha": clean_ksv_pua(raw_pada),
                }
    return ksv_map


def load_kauthuma_refs() -> dict[int, str]:
    ka_path = SCRATCH / "kauthuma_archikam.json"
    if not ka_path.exists():
        curl_download(KA_ARCHIKAM_URL, ka_path)
    ka = json.loads(ka_path.read_text(encoding="utf-8"))["texts"]
    refs: dict[int, str] = {}
    idx = 0
    for x in ka:
        txt = x.get("vaakya_text", "")
        m = re.match(r"^(\d+\.\d+\.\d+)\s+", txt)
        if m:
            idx += 1
            refs[idx] = m.group(1)
    return refs


def match_rv_ids(ksv_map: dict[int, dict]) -> dict[int, str]:
    rv_path = SCRATCH / "rv_search_index.json"
    if not rv_path.exists():
        curl_download(RV_INDEX_URL, rv_path)
    rv_idx = json.loads(rv_path.read_text(encoding="utf-8"))

    rv_by_4: dict[str, list[tuple[str, str]]] = {}
    for item in rv_idx:
        nt = norm_skt(item["t"])
        for i in range(0, max(1, len(nt) - 4), 3):
            rv_by_4.setdefault(nt[i : i + 4], []).append((item["id"], nt))

    rv_overrides = {
        25: "6.16.43",
        117: "8.72.12",
        139: "1.18.1",
        140: "8.93.18",
        142: "8.64.7",
        166: "1.8.5",
        173: "8.93.28",
        203: "4.30.1",
        213: "8.93.25",
        285: "7.32.8",
        289: "8.33.4",
        292: "8.1.6",
        295: "8.1.10",
        301: "8.3.17",
        307: "8.1.20",
        351: "6.44.1",
        366: "5.38.1",
        402: "8.21.3",
        439: "5.31.4",
        447: "8.56.5",
        491: "9.41.1",
        583: "9.108.3",
        614: "3.5.5",
        619: "10.90.2",
        620: "10.90.3",
        621: "10.90.5",
    }

    ksv_to_rv: dict[int, str] = {}
    for ksv_num, info in sorted(ksv_map.items()):
        if ksv_num in rv_overrides:
            ksv_to_rv[ksv_num] = rv_overrides[ksv_num]
            continue
        nk = norm_skt(info["ksv_samhita"])
        counts: dict[str, tuple[int, str]] = {}
        for i in range(0, max(1, len(nk) - 4), 3):
            for rid, nt in rv_by_4.get(nk[i : i + 4], []):
                prev = counts.get(rid)
                counts[rid] = (prev[0] + 1 if prev else 1, nt)
        top = sorted(counts.items(), key=lambda x: x[1][0], reverse=True)[:15]
        best_r, best_id = 0.0, None
        for rid, (_, nt) in top:
            r = SequenceMatcher(None, nk, nt).ratio()
            if r > best_r:
                best_r = r
                best_id = rid
        if best_id and best_r >= 0.65:
            ksv_to_rv[ksv_num] = best_id
    return ksv_to_rv


def fetch_rv_bhashyas(rv_ids: set[str]) -> dict[str, str]:
    cache_path = SCRATCH / "rv_bhashya.json"
    cached: dict[str, dict] = {}
    if cache_path.exists():
        cached = json.loads(cache_path.read_text(encoding="utf-8"))

    missing = sorted(rid for rid in rv_ids if rid not in cached or not cached[rid].get("sayanaBhashya"))

    def _fetch(rid: str) -> tuple[str, str]:
        m, s, r = rid.split(".")
        url = f"https://raw.githubusercontent.com/hvram1/rigveda.sanatana.in/main/src/data/{int(m):03d}/{int(s):03d}/{int(r):03d}.json"
        raw = curl_download(url)
        try:
            d = json.loads(raw)
            return rid, d.get("sayanaBhashya", "")
        except Exception:
            return rid, ""

    if missing:
        print(f"Fetching {len(missing)} missing RV Sayana Bhashya JSONs...")
        with ThreadPoolExecutor(max_workers=12) as ex:
            for fut in as_completed([ex.submit(_fetch, rid) for rid in missing]):
                rid, sb = fut.result()
                cached[rid] = {"sayanaBhashya": sb}
        cache_path.write_text(json.dumps(cached, ensure_ascii=False, indent=2), encoding="utf-8")

    return {rid: cached.get(rid, {}).get("sayanaBhashya", "") for rid in rv_ids}


def clean_bhashya_html(raw: str) -> str:
    if not raw:
        return ""
    paras = re.findall(r"<p[^>]*>(.*?)</p>", raw, flags=re.DOTALL | re.IGNORECASE)
    if paras:
        cleaned = []
        for p in paras:
            p = re.sub(r"<[^>]+>", " ", p)
            p = re.sub(r"\s+", " ", p).strip()
            if p:
                cleaned.append(p)
        res = "\n\n".join(cleaned)
    else:
        txt = re.sub(r"<[^>]+>", " ", raw)
        res = re.sub(r"\s+", " ", txt).strip()
    if "sayana bhashya empty" in res.lower() or not re.search(r"[\u0900-\u097f]", res):
        return ""
    return res


def load_sv_english_map() -> dict[tuple[int, int, int], str]:
    sv_path = SCRATCH / "dharmic_samaveda.json"
    if not sv_path.exists():
        curl_download(SV_ENGLISH_URL, sv_path)
    sv = json.loads(sv_path.read_text(encoding="utf-8"))["verses"]
    sv_map: dict[tuple[int, int, int], str] = {}
    for v in sv:
        if v.get("part") == "FIRST PART":
            b = ROMAN.get(v["book"].replace("Book ", "").strip(), 0)
            c = ROMAN.get(v["chapter"].replace("Chapter ", "").strip(), 0)
            d = ROMAN.get((v.get("section") or "").replace("Decade ", "").strip(), 0)
            sv_map[(b, (c - 1) * 5 + d, int(v["verse"]))] = v["text"].strip()
    return sv_map


def fetch_deva_veda_rv_english(rv_ids: set[str]) -> dict[str, str]:
    """Fetch Griffith Rigveda English from indraai/deva.veda by mandala book JSON."""
    mandalas = sorted(set(int(rid.split(".")[0]) for rid in rv_ids))
    book_dir = SCRATCH / "deva_veda_rv"
    book_dir.mkdir(parents=True, exist_ok=True)
    sukta_verses: dict[str, list[str]] = {}

    for m in mandalas:
        bpath = book_dir / f"{m:02d}.json"
        if not bpath.exists():
            curl_download(f"{DEVA_VEDA_RV_BASE}/{m:02d}.json", bpath)
        data = json.loads(bpath.read_text(encoding="utf-8")).get("data", [])
        for hymn in data:
            key = str(hymn.get("key", ""))
            # key is e.g. "01024" or "10090"
            if len(key) == 5 and key.isdigit():
                hm = int(key[:2])
                hs = int(key[2:])
                content = hymn.get("content", "")
                paras = [
                    line[2:].strip()
                    for line in content.splitlines()
                    if line.startswith("p:") and line[2:].strip()
                ]
                sukta_verses[f"{hm}.{hs}"] = paras

    result: dict[str, str] = {}
    for rid in rv_ids:
        m_s, s_s, r_s = rid.split(".")
        r_idx = int(r_s) - 1
        verses = sukta_verses.get(f"{int(m_s)}.{int(s_s)}", [])
        if 0 <= r_idx < len(verses):
            txt = verses[r_idx]
            # Strip leading verse numbers like "1 " or "10. " if present
            txt = re.sub(r"^\d+[\.\,\s]+", "", txt).strip()
            if txt:
                result[rid] = txt[0].upper() + txt[1:]
    return result


def normalize_english(text: str) -> str:
    if not text:
        return ""
    s = text.replace("\u0097", " — ").replace("\r", " ").replace("\n", " ")
    s = re.sub(r"\s+", " ", s).strip()
    return s


def main() -> None:
    print("[1/5] Loading unique KSV mantras from Excel reconciliation tables...")
    ksv_map = load_unique_ksv_from_excels()
    print(f"      Loaded {len(ksv_map)} unique KSV mantras.")

    print("[2/5] Loading Kauthuma Archikam structural references...")
    kauthuma_refs = load_kauthuma_refs()

    print("[3/5] Matching KSV mantras to Rigveda (for Sayana Bhashya)...")
    ksv_to_rv = match_rv_ids(ksv_map)
    print(f"      Matched {len(ksv_to_rv)} / {len(ksv_map)} to Rigveda.")

    print("[4/5] Fetching Sayana Bhashya & English translations...")
    rv_bhashyas = fetch_rv_bhashyas(set(ksv_to_rv.values()))
    sv_en_map = load_sv_english_map()

    missing_en_rv_ids: set[str] = set()
    for ksv_num in ksv_map:
        ref = kauthuma_refs.get(ksv_num, "")
        in_sv = False
        if ksv_num <= 585 and ref:
            b, dec, ver = [int(z) for z in ref.split(".")]
            in_sv = (b, dec, ver) in sv_en_map
        if not in_sv and ksv_num in ksv_to_rv:
            missing_en_rv_ids.add(ksv_to_rv[ksv_num])

    rv_en_map = fetch_deva_veda_rv_english(missing_en_rv_ids) if missing_en_rv_ids else {}

    print("[5/5] Writing data/corpora/bhashyam/sayana_bhashyam.json...")
    entries: dict[str, dict] = {}
    stats = {"with_bhashya": 0, "with_english": 0, "with_both": 0}

    for ksv_num in sorted(ksv_map):
        info = ksv_map[ksv_num]
        ref = kauthuma_refs.get(ksv_num, "")
        rv_id = ksv_to_rv.get(ksv_num)
        bhashya = clean_bhashya_html(rv_bhashyas.get(rv_id, "")) if rv_id else ""

        en = ""
        en_src = ""
        if ksv_num <= 585 and ref:
            b, dec, ver = [int(z) for z in ref.split(".")]
            en = sv_en_map.get((b, dec, ver), "")
            if en:
                en_src = "Griffith (Samaveda)"
        if not en and rv_id and rv_id in rv_en_map:
            en = rv_en_map[rv_id]
            en_src = f"Griffith (Rigveda {rv_id})"
        en = normalize_english(en)

        if bhashya:
            stats["with_bhashya"] += 1
        if en:
            stats["with_english"] += 1
        if bhashya and en:
            stats["with_both"] += 1

        if ksv_num <= 366:
            ws_vol = "सामवेदसंहिता_भागः_१"
        elif ksv_num <= 650:
            ws_vol = "सामवेदसंहिता_भागः_२"
        else:
            ws_vol = "सामवेदसंहिता-भागः_३"

        entries[str(ksv_num)] = {
            "ksv_num": ksv_num,
            "ksv_ref": ref,
            "rv_ref": rv_id or "",
            "ksv_samhita": info["ksv_samhita"],
            "ksv_padapatha": info["ksv_padapatha"],
            "sanskrit_bhashya": bhashya,
            "english_meaning": en,
            "english_source": en_src,
            "wikisource_url": f"https://sa.wikisource.org/wiki/{ws_vol}",
        }

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out_path = OUT_DIR / "sayana_bhashyam.json"

    # Merge reproducible Mahanamni & Purvarchika/Aranyakam (B. R. Sharma HOS 2000),
    # remaining Chowkhamba OCR fallback (if any), and non-KSV extras.
    mahanamni_patch_path = OUT_DIR / "mahanamni_bhashya_patch.json"
    if mahanamni_patch_path.exists():
        mahanamni_patch = json.loads(mahanamni_patch_path.read_text(encoding="utf-8"))
        for k_str, mdata in mahanamni_patch.items():
            if k_str in entries and not (entries[k_str].get("sanskrit_bhashya") or "").strip():
                entries[k_str]["sanskrit_bhashya"] = mdata.get("sanskrit_bhashya", "")
                entries[k_str].pop("needs_proofreading", None)
                if mdata.get("sanskrit_source_note"):
                    entries[k_str]["sanskrit_source_note"] = mdata["sanskrit_source_note"]

    hos_patch_path = OUT_DIR / "hos_bhashya_patch.json"
    if hos_patch_path.exists():
        hos_patch = json.loads(hos_patch_path.read_text(encoding="utf-8"))
        for k_str, hdata in hos_patch.items():
            if k_str in entries and not (entries[k_str].get("sanskrit_bhashya") or "").strip():
                entries[k_str]["sanskrit_bhashya"] = hdata.get("sanskrit_bhashya", "")
                entries[k_str].pop("needs_proofreading", None)
                if hdata.get("sanskrit_source_note"):
                    entries[k_str]["sanskrit_source_note"] = hdata["sanskrit_source_note"]

    chowk_patch_path = OUT_DIR / "chowkhamba_bhashya_patch.json"
    if chowk_patch_path.exists():
        chowk_patch = json.loads(chowk_patch_path.read_text(encoding="utf-8"))
        for k_str, pdata in chowk_patch.items():
            if k_str in entries and not (entries[k_str].get("sanskrit_bhashya") or "").strip():
                entries[k_str]["sanskrit_bhashya"] = pdata.get("sanskrit_bhashya", "")
                entries[k_str]["needs_proofreading"] = bool(pdata.get("needs_proofreading", True))
                if pdata.get("sanskrit_source_note"):
                    entries[k_str]["sanskrit_source_note"] = pdata["sanskrit_source_note"]

    overrides_path = OUT_DIR / "bhashyam_key_overrides.json"
    if overrides_path.exists():
        overrides = json.loads(overrides_path.read_text(encoding="utf-8"))
        for k_str, extra_entry in overrides.get("extra_entries", {}).items():
            entries.setdefault(k_str, extra_entry)

    gloss_patch_path = OUT_DIR / "glosses_en_hi_wilson.json"
    if gloss_patch_path.exists():
        gloss_patch = json.loads(gloss_patch_path.read_text(encoding="utf-8"))
        for k_str, gdata in gloss_patch.items():
            if k_str in entries:
                for fld in ("wilson_meaning", "literal_meaning", "literal_meaning_hi"):
                    if not entries[k_str].get(fld) and gdata.get(fld):
                        entries[k_str][fld] = gdata[fld]

    if out_path.exists():
        prev_entries = json.loads(out_path.read_text(encoding="utf-8")).get("entries", {})
        for k_str, prev in prev_entries.items():
            if k_str in entries:
                for fld in ("wilson_meaning", "literal_meaning", "literal_meaning_hi"):
                    if not entries[k_str].get(fld) and prev.get(fld):
                        entries[k_str][fld] = prev[fld]
                if not entries[k_str].get("sanskrit_bhashya") and prev.get("sanskrit_bhashya"):
                    entries[k_str]["sanskrit_bhashya"] = prev["sanskrit_bhashya"]

    stats["with_bhashya"] = sum(1 for e in entries.values() if (e.get("sanskrit_bhashya") or "").strip())
    stats["with_english"] = sum(1 for e in entries.values() if (e.get("english_meaning") or "").strip())
    stats["with_both"] = sum(
        1 for e in entries.values()
        if (e.get("sanskrit_bhashya") or "").strip() and (e.get("english_meaning") or "").strip()
    )

    payload = {
        "meta": {
            "title": "Sāyaṇa Bhāṣyam & English Meaning (Kauthuma Reference)",
            "total_entries": len(entries),
            "with_sanskrit_bhashya": stats["with_bhashya"],
            "with_english_meaning": stats["with_english"],
            "with_both": stats["with_both"],
            "sanskrit_source": "Sāyaṇācārya Bhāṣya (rigveda.sanatana.in for Rigveda-parallel Ṛks; B. R. Sharma HOS Vol. 57, 2000 critical ed. for Purvārcika, Āraṇyakam & Mahānāmnī non-RV Ṛks; Sanskrit Wikisource for KSV #10; KSV Saṃhitā & Padapāṭha from JSV–KSV Reconciliation Table)",
            "english_source": "Ralph T. H. Griffith (The Hymns of the Sāmaveda, 1895 / Rigveda parallel)",
            "with_chowkhamba_ocr_bhashya": sum(1 for e in entries.values() if e.get("needs_proofreading")),
            "with_literal_meaning": sum(1 for e in entries.values() if (e.get("literal_meaning") or "").strip()),
            "with_literal_meaning_hi": sum(1 for e in entries.values() if (e.get("literal_meaning_hi") or "").strip()),
            "with_wilson_meaning": sum(1 for e in entries.values() if (e.get("wilson_meaning") or "").strip()),
        },
        "entries": entries,
    }
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Saved {out_path} -> total={len(entries)}, bhashya={stats['with_bhashya']}, english={stats['with_english']}, both={stats['with_both']}")

    import sys
    if str(ROOT / "src") not in sys.path:
        sys.path.insert(0, str(ROOT / "src"))
    from core.manifest import compute_paths_sha256, record_stage

    patches_hash = compute_paths_sha256([
        OUT_DIR / "mahanamni_bhashya_patch.json",
        OUT_DIR / "hos_bhashya_patch.json",
        OUT_DIR / "glosses_en_hi_wilson.json",
        OUT_DIR / "bhashyam_key_overrides.json",
    ])
    record_stage(
        "bhashyam",
        "build",
        hashes={
            "bhashyam_sha256": compute_paths_sha256([out_path]),
            "patches_sha256": patches_hash,
        },
        metrics={
            "total_entries": len(entries),
            "with_sanskrit_bhashya": stats["with_bhashya"],
            "with_english_meaning": stats["with_english"],
            "with_literal_meaning": payload["meta"]["with_literal_meaning"],
            "with_literal_meaning_hi": payload["meta"]["with_literal_meaning_hi"],
            "with_wilson_meaning": payload["meta"]["with_wilson_meaning"],
        },
        extra={"output": "data/corpora/bhashyam/sayana_bhashyam.json"},
    )


if __name__ == "__main__":
    main()
