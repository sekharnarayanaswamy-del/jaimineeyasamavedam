"""Chowkhamba OCR cleanup, proofreading workbook exporter, and importer.

Usage:
    python src/tools/chowkhamba_proofreading.py build-clean
    python src/tools/chowkhamba_proofreading.py export
    python src/tools/chowkhamba_proofreading.py apply [--xlsx data/output/JSV_Chowkhamba_Proofreading.xlsx]

Workflow:
    1. `build-clean` extracts/caches the verbatim Chowkhamba OCR source blocks
       (mantra + Sanskrit bhāṣya + Hindi Anvaya) into
       `data/corpora/bhashyam/chowkhamba_ocr_sources.json`, applies safe mechanical
       cleanup (running headers, leaked mantra lines, citation numerals inside
       parentheses, danda/visarga spacing) to `chowkhamba_bhashya_patch.json` and
       `sayana_bhashyam.json`, and exports `data/output/JSV_Chowkhamba_Proofreading.xlsx`.
    2. Proofread manually in Excel using the `Proofread Sanskrit Bhāṣya (Edit Here)`
       column and set `Proofread Status` to `VERIFIED` for reviewed rows.
    3. `apply` syncs reviewed rows back into `chowkhamba_bhashya_patch.json` and
       `sayana_bhashyam.json` (clearing `needs_proofreading` for `VERIFIED` rows).
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = Path(__file__).resolve().parents[2]
BHASHYAM_PATH = ROOT / "data/corpora/bhashyam/sayana_bhashyam.json"
PATCH_PATH = ROOT / "data/corpora/bhashyam/chowkhamba_bhashya_patch.json"
SOURCES_PATH = ROOT / "data/corpora/bhashyam/chowkhamba_ocr_sources.json"
SAMHITA_AST_PATH = ROOT / "data/corpora/samhita/02_ast/Samhita_ast.json"
AARANAM_PATH = ROOT / "data/corpora/aaranam/04_canonical/Aaranam_vargeekaran.json"
XLSX_PATH = ROOT / "data/output/JSV_Chowkhamba_Proofreading.xlsx"

OPENCODE_RAW_TXT = Path(r"C:\Users\sekha\AppData\Local\Temp\opencode\ia_chowk.txt")
OPENCODE_OUT8 = Path(r"C:\Users\sekha\AppData\Local\Temp\opencode\chowk_out8.json")

ARCHIVE_URL = (
    "https://archive.org/details/"
    "siAm_samaveda-samhita-with-sayana-commentary-edited-with-hindi-trans.-by-pt.-rama-sva"
)

DEV_TO_ASCII = str.maketrans("०१२३४५६७८९", "0123456789")

HEADER_RE = re.compile(
    r"(?:सायण|खायण|स््यण|मायण).{0,28}(?:सहित|सहि|भाषानु|माषाचु)|"
    r"(?:सामवेद|सांमवेद|सासघेद्|सामवेद्|सामतेद|खामवेद|सासवेद्).{0,28}(?:संहिता|सँहिता|पर्व|पच|पल|पवे|फथ)"
)

INLINE_HEADER_RES = [
    re.compile(
        r"(?:\S{0,8}\s+)?(?:[कख&§]?\s*)?(?:सायण|खायण|स््यण|मायण)[^\n।॥]{0,35}"
        r"(?:सहित|सहि|भाषानुवाद|भाष्य[^।\n]{0,12})\s*[कख\d०-९\.।]*"
    ),
    re.compile(r"&\s*[^&\n]{5,48}&"),
    re.compile(r"(?:क\.|ह)\s*सांमवेदसंहिता\s+पन्हे\s+पवे\s+क"),
]

# Conservative Devanagari words/fragments inside parentheses that identify citation glosses
PAREN_CITE_HINT_RE = re.compile(
    r"\(\s*(?:[^)]{0,18}[,;:%।][^)]{0,18})\s*\)|"
    r"\(\s*(?:पा|नि|चि|उ|फि|भ्वा|अ|तु|रु|क्र्या|दि|स्वा|तना|चु|या|ग|ण)\b[^)]{0,20}\)"
)


def _norm_ctx(s: str) -> str:
    return re.sub(r"[^क-हअ-औ०-९0-9]", "", s or "")


def extract_raw_context(raw_txt: str, gs: int) -> tuple[str, str]:
    """Slice verbatim Chowkhamba OCR block (mantra + bhāṣya + Hindi Anvaya) and page #."""
    win_hdr = raw_txt[max(0, gs - 2500) : min(len(raw_txt), gs + 2500)]
    book_page = ""
    for ln in win_hdr.splitlines():
        if HEADER_RE.search(ln):
            nums = re.findall(r"(?:^|\s)[०-९0-9]{1,3}(?=\s|$|\.)", ln.strip())
            if not nums:
                nums = re.findall(r"[०-९0-9]{1,3}", ln)
            if nums:
                val = int(nums[0].translate(DEV_TO_ASCII))
                # Page numbers in Pt. Ramaswarup Sharma vol 1/aranyaka sit in 1..400 range
                if 1 <= val <= 450:
                    book_page = str(val)
                    break

    ctx_lo = max(0, gs - 180)
    pre = raw_txt[ctx_lo:gs]
    m_end = list(re.finditer(r"(?:॥|\|\|)\s*[०-९0-9]{1,2}\s*(?:॥|\|\|)|समाप्तः\s*[।\|]?", pre))
    if m_end and (gs - (ctx_lo + m_end[-1].end())) <= 170:
        ctx_lo = ctx_lo + m_end[-1].end()

    ctx_hi = min(len(raw_txt), gs + 2600)
    block = raw_txt[ctx_lo:ctx_hi]
    m_next = re.search(r"\n\s*(?:अथ|अध|अठ|अथै)\s+\S+\s*[।\|]", block[400:])
    if m_next:
        sub = block[: 400 + m_next.start()]
        hits = list(re.finditer(r"॥\s*[०-९0-9]{1,2}\s*॥", sub))
        for h in reversed(hits):
            if (400 + m_next.start()) - h.end() >= 80:
                block = sub[: h.end()]
                break
        else:
            block = sub

    lines = [ln.rstrip() for ln in block.splitlines()]
    compact: list[str] = []
    blank = 0
    for ln in lines:
        if not ln.strip():
            blank += 1
            if blank <= 1:
                compact.append("")
        else:
            blank = 0
            compact.append(ln)
    return "\n".join(compact).strip(), book_page


def build_or_load_sources() -> dict[str, dict]:
    """Load cached raw Chowkhamba blocks, rebuilding from opencode files if available."""
    if OPENCODE_RAW_TXT.exists() and OPENCODE_OUT8.exists():
        raw_txt = OPENCODE_RAW_TXT.read_text(encoding="utf-8", errors="replace")
        o8 = json.loads(OPENCODE_OUT8.read_text(encoding="utf-8"))
        existing = json.loads(SOURCES_PATH.read_text(encoding="utf-8")) if SOURCES_PATH.exists() else {}
        sources: dict[str, dict] = {}
        for k in sorted(o8, key=int):
            blk, pg = extract_raw_context(raw_txt, o8[k]["gstart"])
            sources[k] = {
                "gstart": o8[k]["gstart"],
                "score": o8[k]["score"],
                "book_page": pg or existing.get(k, {}).get("book_page", ""),
                "raw_ocr_block": blk,
            }
        SOURCES_PATH.write_text(json.dumps(sources, ensure_ascii=False, indent=2), encoding="utf-8")
        return sources
    if SOURCES_PATH.exists():
        return json.loads(SOURCES_PATH.read_text(encoding="utf-8"))
    return {}


def clean_sanskrit_draft(k: str, raw_bh: str, raw_blk: str) -> str:
    """Apply safe mechanical boundary, header, citation, and punctuation fixes."""
    t = raw_bh or ""

    # 1. Verified boundary fixes where earlier extraction truncated or leaked mantra text
    if k == "361" and raw_blk and t.startswith("अथवा कश्यप"):
        idx_s = raw_blk.find("देव ऋषिः । पश्यतीति कश्यपः")
        idx_e = raw_blk.find("अथवा कश्यप")
        if idx_s >= 0 and idx_e > idx_s:
            pre_seg = raw_blk[idx_s:idx_e]
            pre_lines: list[str] = []
            for ln in pre_seg.splitlines():
                s = ln.strip()
                if not s or HEADER_RE.search(s) or re.match(r"^[\s`'0-9०-९।॥&®]+$", s):
                    continue
                if pre_lines and pre_lines[-1].endswith("-"):
                    pre_lines[-1] = pre_lines[-1][:-1] + s
                else:
                    pre_lines.append(s)
            if pre_lines:
                t = " ".join(pre_lines) + " " + t

    if k == "139" and raw_blk and "मन्त्रोऽप्येचं" in t and "सोमेबावैरून्धे" not in t:
        idx_s = raw_blk.find("कुरु ब्रह्मणस्पते!")
        idx_e = raw_blk.find("॥ ५ ॥", idx_s) if idx_s >= 0 else -1
        if idx_s >= 0 and idx_e > idx_s:
            tail = ""
            for ln in raw_blk[idx_s:idx_e].splitlines():
                s = ln.strip()
                if not s or HEADER_RE.search(s):
                    continue
                tail = (tail[:-1] + s) if tail.endswith("-") else (tail + " " + s if tail else s)
            pos = t.rfind("कुरु ब्रह्मणस्पते!")
            if pos >= 0 and tail:
                t = t[:pos] + tail

    if k == "366":
        m = re.search(r"अथ\s+सप्तमी", t)
        if m and m.start() > 0:
            t = t[m.start() :]
    if k == "449":
        m = re.search(r"अथ\s+तृतीया", t)
        if m and m.start() > 0:
            t = t[m.start() :]

    # 2. Strip inline running headers leaked across page breaks
    for hre in INLINE_HEADER_RES:
        t = hre.sub(" ", t)

    # 3. Restore Devanagari numerals and '०' inside parenthetical citations stripped earlier
    if raw_blk:
        raw_clean_blk = " ".join(raw_blk.splitlines())
        raw_parens = [(m.start(), re.sub(r"\s+", " ", m.group(0))) for m in re.finditer(r"\([^)\n]{2,32}\)", raw_clean_blk)]

        def restore_paren(m: re.Match[str]) -> str:
            p = m.group(0)
            if not PAREN_CITE_HINT_RE.fullmatch(p):
                return p
            pos = m.start()
            ctx_b = _norm_ctx(t[max(0, pos - 24) : pos])
            ctx_a = _norm_ctx(t[m.end() : min(len(t), m.end() + 24)])
            best_rp = p
            best_score = 0
            for rpos, rp in raw_parens:
                if not re.search(r"[०-९0-9]", rp) and "०" not in rp:
                    continue
                rb = _norm_ctx(raw_clean_blk[max(0, rpos - 28) : rpos])
                ra = _norm_ctx(raw_clean_blk[rpos + len(rp) : rpos + len(rp) + 28])
                sc = 0
                for n in (4, 6, 8):
                    if len(ctx_b) >= n and ctx_b[-n:] in rb:
                        sc += n
                    if len(ctx_a) >= n and ctx_a[:n] in ra:
                        sc += n
                if sc > best_score:
                    best_score = sc
                    best_rp = rp
            return best_rp if best_score >= 6 else p

        t = re.sub(r"\([^)]{1,28}\)", restore_paren, t)

    # 4. Safe punctuation & spacing cleanup
    t = t.replace("\u200c", "").replace("\u200d", "")
    t = t.replace("||", "॥").replace("।।", "॥")
    t = re.sub(r"\|", " । ", t)
    t = re.sub(r'^[\s।॥|,.;:!*~`"\'“”\-ओ]+(?=अ[थधठ]|देव)', "", t)
    t = re.sub(r"[¦§«®&*+=\\{}]", " ", t)
    t = re.sub(r"([\u0900-\u0963\u0966-\u097f])[;:](?=\s|$|[।॥,\)])", r"\1ः", t)
    t = re.sub(r"(?:॥\s*[०-९0-9]{1,3}\s*(?:॥|[क-ह]?)|[।॥]\s*॥)\s*$", "", t)
    t = re.sub(r"\s*॥\s*[क-ह]?\s*$", "", t)
    t = re.sub(r"^\s*[।॥,.;:\-]+\s*", "", t)
    t = re.sub(r"\s*।\s*", " । ", t)
    t = re.sub(r"\s*॥\s*", " ॥ ", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t


def detect_ocr_issues(text: str, score: float) -> list[str]:
    """Identify remaining suspicious OCR artifacts for human reviewer prioritization."""
    flags: list[str] = []
    if score < 0.85:
        flags.append(f"low_score({score:.3f})")
    if len(text) < 180:
        flags.append(f"short({len(text)})")
    if re.search(r"[A-Za-z0-9]", text):
        flags.append("ascii_alnum")
    if re.search(r'["\'!?@#%^~`<>/\[\]]', text):
        flags.append("punct_noise")
    if text.count("(") != text.count(")") or text.count("[") != text.count("]"):
        flags.append("unbalanced_brackets")
    if re.search(r"[ािीुूृॄेैोौंः]\s*्|्\s+[क-ह]|(^|\s)्", text):
        flags.append("orphan_virama")
    if re.search(r"\(\s*[,.\s]*\)", text):
        flags.append("empty_paren")
    if re.search(r"[अ-ह]\s-\s|\S-\s|\s-\S", text):
        flags.append("hyphen_break")
    return flags


def collect_jsv_locations() -> dict[str, list[dict]]:
    """Map bhashyam_key -> JSV Samhita/Aranyakam locations and Rik texts."""
    loc_map: dict[str, list[dict]] = {}

    sam = json.loads(SAMHITA_AST_PATH.read_text(encoding="utf-8"))
    for ss in sam.get("supersections", []):
        kanda = ss.get("name", "")
        for sec in ss.get("sections", []):
            sec_title = sec.get("name", "")
            for sub in sec.get("subsections", []):
                sama_hdr = sub.get("header", "")
                for ref in sub.get("rig_references", []):
                    bk = ref.get("bhashyam_key") or (str(ref["ksv_num"]) if ref.get("ksv_num") else "")
                    if bk:
                        loc_map.setdefault(bk, []).append(
                            {
                                "label": f"Saṃhitā · {kanda} · {sec_title} · {sama_hdr} (#{ref.get('Global_Rik_Num', '')})",
                                "rik_text": (ref.get("text") or "").strip(),
                            }
                        )

    aar = json.loads(AARANAM_PATH.read_text(encoding="utf-8"))
    for item in aar.get("items", []):
        parva = item.get("parva", "")
        khanda = item.get("khanda", "")
        sama_hdr = item.get("samam_header", "")
        for ref in item.get("rig_references", []):
            bk = ref.get("bhashyam_key") or (str(ref["ksv_num"]) if ref.get("ksv_num") else "")
            if bk:
                loc_map.setdefault(bk, []).append(
                    {
                        "label": f"Āraṇyakam · {parva} · {khanda} · {sama_hdr} (#{ref.get('Global_Rik_Num', '')})",
                        "rik_text": (ref.get("text") or "").strip(),
                    }
                )
    return loc_map


def export_workbook(xlsx_path: Path = XLSX_PATH, preserve_existing: bool = True) -> None:
    """Export all Chowkhamba OCR entries + original source blocks to Excel."""
    bdata = json.loads(BHASHYAM_PATH.read_text(encoding="utf-8"))
    entries = bdata.get("entries", {})
    patch = json.loads(PATCH_PATH.read_text(encoding="utf-8")) if PATCH_PATH.exists() else {}
    sources = json.loads(SOURCES_PATH.read_text(encoding="utf-8")) if SOURCES_PATH.exists() else {}
    loc_map = collect_jsv_locations()

    # Preserve existing manual edits / VERIFIED statuses if workbook already exists
    prior_edits: dict[str, tuple[str, str, str]] = {}
    if preserve_existing and xlsx_path.exists():
        old_wb = load_workbook(xlsx_path, data_only=True)
        if "Chowkhamba_Proofreading" in old_wb.sheetnames:
            ws_old = old_wb["Chowkhamba_Proofreading"]
            for r in range(2, ws_old.max_row + 1):
                k_val = ws_old.cell(r, 1).value
                if k_val is None:
                    continue
                k_str = str(k_val).strip()
                prior_edits[k_str] = (
                    str(ws_old.cell(r, 12).value or "").strip(),
                    str(ws_old.cell(r, 13).value or "").strip(),
                    str(ws_old.cell(r, 14).value or "").strip(),
                )

    wb = Workbook()
    ws = wb.active
    ws.title = "Chowkhamba_Proofreading"

    headers = [
        "KSV #",
        "KSV Ref",
        "Book Page",
        "OCR Score",
        "JSV Locations",
        "Detected Issues",
        "KSV Mantra (Saṃhitā)",
        "KSV Padapāṭha",
        "JSV Rik Text",
        "Chowkhamba Raw OCR Block (Original Mantra + Bhāṣya + Hindi Anvaya)",
        "Auto-Cleaned Sanskrit Bhāṣya (Draft)",
        "Proofread Sanskrit Bhāṣya (Edit Here)",
        "Proofread Status",
        "Reviewer Notes",
        "Archive.org Book Link",
    ]
    ws.append(headers)

    hdr_fill = PatternFill("solid", fgColor="3B2F2F")
    hdr_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    edit_fill = PatternFill("solid", fgColor="FFF9E6")
    verified_fill = PatternFill("solid", fgColor="E8F5E9")
    warn_fill = PatternFill("solid", fgColor="FDECEA")
    thin = Side(style="thin", color="D0C8B8")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)

    for col_idx in range(1, len(headers) + 1):
        c = ws.cell(1, col_idx)
        c.fill = hdr_fill
        c.font = hdr_font
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = border
    ws.row_dimensions[1].height = 30

    # Collect keys from patch + any entries still marked needs_proofreading
    keys = sorted(
        {k for k in patch} | {k for k, v in entries.items() if v.get("needs_proofreading")},
        key=int,
    )

    body_font = Font(name="Nirmala UI", size=10.5)
    mono_font = Font(name="Consolas", size=9.5)

    row_idx = 2
    for k in keys:
        entry = entries.get(k, {})
        pdata = patch.get(k, {})
        src = sources.get(k, {})

        score = float(pdata.get("chowk_score", src.get("score", 0.0)))
        draft = (entry.get("sanskrit_bhashya") or pdata.get("sanskrit_bhashya") or "").strip()
        raw_blk = src.get("raw_ocr_block", "")
        book_pg = src.get("book_page", "")
        issues = detect_ocr_issues(draft, score)

        locs = loc_map.get(k, [])
        loc_text = "\n".join(x["label"] for x in locs)
        jsv_rik = locs[0]["rik_text"] if locs else ""

        prev_edit, prev_status, prev_notes = prior_edits.get(k, ("", "", ""))
        is_verified = (
            (prev_status == "VERIFIED")
            or (bool(entry.get("sanskrit_bhashya")) and not entry.get("needs_proofreading", False))
            or (not entry.get("needs_proofreading", True) and not pdata.get("needs_proofreading", True))
        )
        status_val = "VERIFIED" if is_verified else "NEEDS_PROOFREADING"
        note_val = prev_notes or entry.get("sanskrit_source_note", "")
        edit_val = draft if (is_verified and entry.get("sanskrit_source_note", "").startswith("Sāyaṇa Bhāṣya")) else (prev_edit if prev_edit else draft)

        row_vals = [
            int(k),
            entry.get("ksv_ref", ""),
            int(book_pg) if str(book_pg).isdigit() else book_pg,
            round(score, 3),
            loc_text,
            ", ".join(issues),
            entry.get("ksv_samhita", ""),
            entry.get("ksv_padapatha", ""),
            jsv_rik,
            raw_blk,
            draft,
            edit_val,
            status_val,
            note_val,
            ARCHIVE_URL,
        ]
        ws.append(row_vals)

        for col_idx in range(1, len(headers) + 1):
            cell = ws.cell(row_idx, col_idx)
            cell.border = border
            cell.font = mono_font if col_idx in (4, 6, 15) else body_font
            cell.alignment = Alignment(
                vertical="top",
                horizontal="center" if col_idx in (1, 2, 3, 4, 13) else "left",
                wrap_text=True,
            )

        ws.cell(row_idx, 12).fill = verified_fill if status_val == "VERIFIED" else edit_fill
        ws.cell(row_idx, 13).fill = verified_fill if status_val == "VERIFIED" else edit_fill
        if score < 0.85 or len(issues) >= 3:
            ws.cell(row_idx, 4).fill = warn_fill
            ws.cell(row_idx, 6).fill = warn_fill

        max_lines = max(
            raw_blk.count("\n") + 1,
            len(raw_blk) // 48 + 1,
            len(draft) // 48 + 1,
            len(loc_text.splitlines()) + 1,
            4,
        )
        ws.row_dimensions[row_idx].height = min(max(max_lines * 14.5, 58), 260)
        row_idx += 1

    dv = DataValidation(type="list", formula1='"NEEDS_PROOFREADING,VERIFIED"', allow_blank=False)
    ws.add_data_validation(dv)
    if row_idx > 2:
        dv.add(f"M2:M{row_idx - 1}")

    widths = [8, 10, 10, 10, 36, 26, 36, 36, 36, 56, 56, 58, 20, 26, 34]
    for idx, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(idx)].width = w

    ws.freeze_panes = "D2"
    ws.auto_filter.ref = f"A1:{get_column_letter(len(headers))}{max(row_idx - 1, 1)}"

    # Sheet 2: Pending 4 KSVs & Flagged 6 JSV-only Riks
    ws2 = wb.create_sheet("Pending_And_Flagged")
    ws2_headers = [
        "Key",
        "Status",
        "KSV Ref",
        "JSV Locations",
        "KSV Mantra (Saṃhitā)",
        "KSV Padapāṭha",
        "JSV Rik Text",
        "Sanskrit Bhāṣya (Edit Here if Sourced)",
        "Notes / Reference",
    ]
    ws2.append(ws2_headers)
    for col_idx in range(1, len(ws2_headers) + 1):
        c = ws2.cell(1, col_idx)
        c.fill = hdr_fill
        c.font = hdr_font
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = border
    ws2.row_dimensions[1].height = 28

    pending_keys = ["643", "646", "649", "650", "JSV-SAM-115", "JSV-SAM-116", "JSV-SAM-234", "JSV-AAR-16", "JSV-AAR-20", "JSV-AAR-77"]
    r2 = 2
    for pk in pending_keys:
        ent = entries.get(pk, {})
        locs = loc_map.get(pk, [])
        status = "KSV_NO_BHASHYA" if pk.isdigit() else "NO_KSV_RIK"
        ws2.append([
            pk,
            status,
            ent.get("ksv_ref", ""),
            "\n".join(x["label"] for x in locs),
            ent.get("ksv_samhita", ""),
            ent.get("ksv_padapatha", ""),
            locs[0]["rik_text"] if locs else "",
            ent.get("sanskrit_bhashya", ""),
            ent.get("wikisource_url", "") or ent.get("sanskrit_source_note", ""),
        ])
        for col_idx in range(1, len(ws2_headers) + 1):
            c = ws2.cell(r2, col_idx)
            c.border = border
            c.font = body_font
            c.alignment = Alignment(vertical="top", wrap_text=True)
        ws2.row_dimensions[r2].height = 68
        r2 += 1

    for idx, w in enumerate([14, 18, 10, 40, 42, 40, 42, 54, 42], start=1):
        ws2.column_dimensions[get_column_letter(idx)].width = w
    ws2.freeze_panes = "C2"

    xlsx_path.parent.mkdir(parents=True, exist_ok=True)
    out_path = xlsx_path
    try:
        wb.save(out_path)
    except PermissionError:
        out_path = xlsx_path.with_name(f"{xlsx_path.stem}_updated{xlsx_path.suffix}")
        wb.save(out_path)
        print(f"[WARNING] {xlsx_path} is open/locked; wrote updated workbook to {out_path}")
    print(f"Exported {row_idx - 2} proofreading entries + {len(pending_keys)} pending/flagged rows -> {out_path}")


def cmd_build_clean() -> None:
    sources = build_or_load_sources()
    patch = json.loads(PATCH_PATH.read_text(encoding="utf-8"))
    bdata = json.loads(BHASHYAM_PATH.read_text(encoding="utf-8"))
    entries = bdata.get("entries", {})

    changed = 0
    for k, pdata in patch.items():
        raw_bh = pdata.get("sanskrit_bhashya", "")
        raw_blk = sources.get(k, {}).get("raw_ocr_block", "")
        cleaned = clean_sanskrit_draft(k, raw_bh, raw_blk)
        if cleaned != raw_bh:
            changed += 1
        pdata["sanskrit_bhashya"] = cleaned
        if k in entries:
            entries[k]["sanskrit_bhashya"] = cleaned
            entries[k]["needs_proofreading"] = bool(pdata.get("needs_proofreading", True))
            if pdata.get("sanskrit_source_note"):
                entries[k]["sanskrit_source_note"] = pdata["sanskrit_source_note"]

    PATCH_PATH.write_text(json.dumps(patch, ensure_ascii=False, indent=2), encoding="utf-8")
    bdata["meta"]["with_sanskrit_bhashya"] = sum(
        1 for e in entries.values() if (e.get("sanskrit_bhashya") or "").strip()
    )
    bdata["meta"]["with_chowkhamba_ocr_bhashya"] = sum(
        1 for e in entries.values() if e.get("needs_proofreading")
    )
    BHASHYAM_PATH.write_text(json.dumps(bdata, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Cleaned {changed} / {len(patch)} Chowkhamba entries and updated patch + sayana_bhashyam.json")
    export_workbook(XLSX_PATH, preserve_existing=False)


def cmd_apply(xlsx_path: Path = XLSX_PATH) -> None:
    if not xlsx_path.exists():
        raise FileNotFoundError(f"Workbook not found: {xlsx_path}")
    wb = load_workbook(xlsx_path, data_only=True)
    ws = wb["Chowkhamba_Proofreading"]

    patch = json.loads(PATCH_PATH.read_text(encoding="utf-8"))
    bdata = json.loads(BHASHYAM_PATH.read_text(encoding="utf-8"))
    entries = bdata.get("entries", {})

    updated_text = 0
    verified_count = 0
    for r in range(2, ws.max_row + 1):
        k_val = ws.cell(r, 1).value
        if k_val is None:
            continue
        k = str(k_val).strip()
        edited = re.sub(r"\s+", " ", str(ws.cell(r, 12).value or "")).strip()
        status = str(ws.cell(r, 13).value or "NEEDS_PROOFREADING").strip().upper()
        needs_pr = status != "VERIFIED"
        if not needs_pr:
            verified_count += 1

        if k in patch:
            if edited and edited != patch[k].get("sanskrit_bhashya", ""):
                patch[k]["sanskrit_bhashya"] = edited
                updated_text += 1
            patch[k]["needs_proofreading"] = needs_pr
            if not needs_pr:
                patch[k]["sanskrit_source_note"] = (
                    "Sāyaṇa Bhāṣya (proofread from Chowkhamba Vidyabhawan 1994 ed.)."
                )
        if k in entries:
            if edited:
                entries[k]["sanskrit_bhashya"] = edited
            entries[k]["needs_proofreading"] = needs_pr
            if not needs_pr:
                entries[k]["sanskrit_source_note"] = (
                    "Sāyaṇa Bhāṣya (proofread from Chowkhamba Vidyabhawan 1994 ed.)."
                )

    PATCH_PATH.write_text(json.dumps(patch, ensure_ascii=False, indent=2), encoding="utf-8")
    bdata["meta"]["with_chowkhamba_ocr_bhashya"] = sum(
        1 for e in entries.values() if e.get("needs_proofreading")
    )
    BHASHYAM_PATH.write_text(json.dumps(bdata, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Applied {xlsx_path}: updated_text={updated_text}, verified={verified_count}, still_needs_proofreading={bdata['meta']['with_chowkhamba_ocr_bhashya']}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Chowkhamba OCR cleanup and Excel proofreading sync")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("build-clean", help="Clean patch cleanly from raw Chowkhamba OCR + export Excel")
    p_exp = sub.add_parser("export", help="Export proofreading Excel workbook")
    p_exp.add_argument("--no-preserve", action="store_true", help="Do not preserve prior edits in Excel")
    p_app = sub.add_parser("apply", help="Apply manual Excel edits back into JSON corpora")
    p_app.add_argument("--xlsx", type=Path, default=XLSX_PATH)

    args = parser.parse_args()
    if args.cmd == "build-clean":
        cmd_build_clean()
    elif args.cmd == "export":
        export_workbook(XLSX_PATH, preserve_existing=not args.no_preserve)
    elif args.cmd == "apply":
        cmd_apply(args.xlsx)


if __name__ == "__main__":
    main()
