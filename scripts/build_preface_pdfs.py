#!/usr/bin/env python3
"""
Compile Preface Draft (English & Hindi) into A4 and B5 Crown (180x228mm, twoside)
LaTeX PDFs matching the Jaimineeya Samavedam book templates.

Also emits modular LaTeX partials (frontmatter preface + backmatter bibliography)
in build/preface_pdf/partials/ for direct inclusion in the full Volume I & II books.

Outputs in docs/:
  - PREFACE_DRAFT_A4.pdf
  - PREFACE_DRAFT_Book_B5_Crown.pdf
  - PREFACE_DRAFT_HI_A4.pdf
  - PREFACE_DRAFT_HI_Book_B5_Crown.pdf
"""

import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DOCS_DIR = ROOT_DIR / "docs"
BUILD_DIR = ROOT_DIR / "build" / "preface_pdf"
PARTIALS_DIR = BUILD_DIR / "partials"
FONTS_DIR = str(ROOT_DIR / "fonts").replace("\\", "/") + "/"

# Devanagari block + Vedic extensions + dandas
DEVA_CHAR_RE = re.compile(r"([\u0900-\u097F\u1CD0-\u1CFF\uA8E0-\uA8FF]+(?:\s+[\u0900-\u097F\u1CD0-\u1CFF\uA8E0-\uA8FF।॥]+)*)")
# Pure Latin / IAST / digits / common ASCII punctuation (never matches LaTeX backslashes/braces)
LATIN_CHAR_RE = re.compile(r"([A-Za-z0-9\u00C0-\u024F\u1E00-\u1EFF][A-Za-z0-9\u00C0-\u024F\u1E00-\u1EFF.,:;/'\"()\[\]\-+–—·*&%#=_ ]*)")


def escape_tex(text: str) -> str:
    """Escape LaTeX special characters in plain text."""
    replacements = [
        ("\\", r"\textbackslash{}"),
        ("&", r"\&"),
        ("%", r"\%"),
        ("$", r"\$"),
        ("#", r"\#"),
        ("_", r"\_"),
        ("{", r"\{"),
        ("}", r"\}"),
        ("~", r"\textasciitilde{}"),
        ("^", r"\textasciicircum{}"),
    ]
    for old, new in replacements:
        text = text.replace(old, new)
    return text


def escape_and_wrap(text: str, lang: str, plain_bookmark: bool = False) -> str:
    """Split text into script segments FIRST, then escape each segment safely."""
    if plain_bookmark:
        return escape_tex(text)

    if lang == "en":
        parts = []
        pos = 0
        for m in DEVA_CHAR_RE.finditer(text):
            if m.start() > pos:
                parts.append(escape_tex(text[pos:m.start()]))
            parts.append(r"{\devafont " + escape_tex(m.group(1)) + "}")
            pos = m.end()
        if pos < len(text):
            parts.append(escape_tex(text[pos:]))
        return "".join(parts)
    else:
        parts = []
        pos = 0
        for m in LATIN_CHAR_RE.finditer(text):
            if m.start() > pos:
                parts.append(escape_tex(text[pos:m.start()]))
            seg = m.group(1)
            if seg.strip():
                parts.append(r"{\latinfont " + escape_tex(seg) + "}")
            else:
                parts.append(escape_tex(seg))
            pos = m.end()
        if pos < len(text):
            parts.append(escape_tex(text[pos:]))
        return "".join(parts)


def format_inline(text: str, lang: str, in_table: bool = False, plain_bookmark: bool = False) -> str:
    """Convert inline markdown (**bold**, *italic*, `code`, [label](url)) into LaTeX."""
    text = re.sub(r"</?[^>]+>", "", text)

    pattern = re.compile(
        r"(`[^`]+`)"
        r"|(\[[^\]]+\]\([^)]+\))"
        r"|(\*\*\*(?:(?!\*\*\*).)+\*\*\*)"
        r"|(\*\*(?:(?!\*\*).)+\*\*)"
        r"|(\*[^*]+\*)"
    )

    pos = 0
    out_parts = []
    for m in pattern.finditer(text):
        if m.start() > pos:
            out_parts.append(escape_and_wrap(text[pos:m.start()], lang, plain_bookmark))

        tok = m.group(0)
        if tok.startswith("`"):
            inner = tok[1:-1]
            if plain_bookmark:
                out_parts.append(escape_tex(inner))
            elif re.search(r"[\u0900-\u097F\u1CD0-\u1CFF]", inner):
                esc = escape_tex(inner)
                if inner.startswith("(") and inner.endswith(")"):
                    out_parts.append(r"\textcolor{SwaraRed}{{\devafont " + esc + r"}}")
                else:
                    out_parts.append(r"{\devafont " + esc + r"}")
            else:
                esc_tt = escape_tex(inner).replace(r"\_", r"\_\allowbreak{}").replace("/", r"/\allowbreak{}")
                out_parts.append(r"{\small\ttfamily " + esc_tt + r"}")
        elif tok.startswith("[") and "](" in tok:
            m_link = re.match(r"^\[([^\]]+)\]\(([^)]+)\)$", tok)
            if m_link:
                lbl, url = m_link.group(1), m_link.group(2)
                lbl_tex = format_inline(lbl, lang, in_table=in_table, plain_bookmark=plain_bookmark)
                if not plain_bookmark and url.startswith("http"):
                    out_parts.append(r"\href{" + escape_tex(url) + r"}{" + lbl_tex + r"}")
                else:
                    out_parts.append(lbl_tex)
            else:
                out_parts.append(escape_and_wrap(tok, lang, plain_bookmark))
        elif tok.startswith("***"):
            inner = tok[3:-3]
            if plain_bookmark:
                out_parts.append(escape_tex(inner))
            else:
                out_parts.append(r"\textbf{\textit{" + format_inline(inner, lang, in_table=in_table) + r"}}")
        elif tok.startswith("**"):
            inner = tok[2:-2]
            if plain_bookmark:
                out_parts.append(escape_tex(inner))
            else:
                inner_tex = format_inline(inner, lang, in_table=in_table)
                if in_table and re.fullmatch(r"[\u0900-\u097F\u1CD0-\u1CFF]+", inner.strip()):
                    out_parts.append(r"\textcolor{SwaraRed}{\textbf{" + inner_tex + r"}}")
                else:
                    out_parts.append(r"\textbf{" + inner_tex + r"}")
        elif tok.startswith("*"):
            inner = tok[1:-1]
            if plain_bookmark:
                out_parts.append(escape_tex(inner))
            elif inner.startswith("[") and inner.endswith("]"):
                out_parts.append(r"\textcolor{AccentBrown}{\textit{" + escape_and_wrap(inner, lang) + r"}}")
            else:
                out_parts.append(r"\textit{" + escape_and_wrap(inner, lang) + r"}")

        pos = m.end()

    if pos < len(text):
        out_parts.append(escape_and_wrap(text[pos:], lang, plain_bookmark))

    res = "".join(out_parts)
    if not plain_bookmark:
        res = res.replace("→", r"$\rightarrow$")
    return res


def get_table_col_specs(headers: list[str], is_book: bool) -> str:
    """Return calibrated LaTeX column specs fitting cleanly inside A4 (174mm) and B5 Crown (147mm)."""
    n = len(headers)
    # With \tabcolsep=4pt, n columns consume ~2.8mm * n in padding + rules.
    if n == 4 and ("Anatomical" in headers[2] or "शारीरिक" in headers[2]):
        return r"r p{34mm} p{72mm} p{36mm}" if not is_book else r"r p{28mm} p{56mm} p{30mm}"
    if n == 5:  # Group 1-5 Svara tables (col 4 wraps long 'Compound (...)' cleanly)
        return r"r c p{44mm} >{\centering\arraybackslash}p{22mm} p{58mm}" if not is_book else r"r c p{36mm} >{\centering\arraybackslash}p{18mm} p{44mm}"
    if n == 4 and ("Accent" in headers[1] or "स्वर-चिह्न" in headers[1]):
        return r"r c p{36mm} p{82mm}" if not is_book else r"r c p{30mm} p{66mm}"
    if n == 4 and ("Division" in headers[0] or "विभाग" in headers[0]):
        return r"p{44mm} c r p{70mm}" if not is_book else r"p{36mm} c r p{56mm}"
    w = int((152 if not is_book else 124) / n)
    return " ".join([f"p{{{w}mm}}"] * n)


def parse_markdown_to_latex(md_text: str, lang: str, is_book: bool, add_toc: bool = True) -> tuple[str, str]:
    """
    Parse the Preface Markdown into two LaTeX strings:
      - front_tex: Sections 1–7 (Front Matter)
      - bib_tex: Section 8 (Bibliography, suitable for standalone or Back Matter)
    """
    lines = md_text.splitlines()
    start_idx = 0
    for idx, line in enumerate(lines):
        if line.startswith("## 1.") or line.startswith("## १."):
            start_idx = idx
            break

    front_out = []
    bib_out = []
    target = front_out

    i = start_idx
    n = len(lines)

    while i < n:
        line = lines[i]
        stripped = line.strip()

        if stripped == "---" or stripped.startswith("> **आर्ष विद्या"):
            i += 1
            continue

        if stripped.startswith("## 8.") or stripped.startswith("## ८."):
            target = bib_out

        # Headings (use \texorpdfstring so PDF outlines are clean)
        if stripped.startswith("## "):
            heading = stripped[3:].strip()
            h_tex = format_inline(heading, lang)
            h_plain = format_inline(heading, lang, plain_bookmark=True)
            pdf_title = rf"\texorpdfstring{{{h_tex}}}{{{h_plain}}}"
            if len(target) > 0 and stripped.startswith("## 8."):
                target.append(r"\clearpage")
            target.append(r"\jsvprefaceheading{" + h_tex + r"}")
            if add_toc:
                target.append(r"\addcontentsline{toc}{section}{" + pdf_title + r"}")
            target.append(r"\markboth{" + h_tex + r"}{" + h_tex + r"}")
            i += 1
            continue

        if stripped.startswith("### "):
            heading = stripped[4:].strip()
            h_tex = format_inline(heading, lang)
            h_plain = format_inline(heading, lang, plain_bookmark=True)
            pdf_title = rf"\texorpdfstring{{{h_tex}}}{{{h_plain}}}"
            target.append(r"\jsvprefacesubheading{" + h_tex + r"}")
            if add_toc:
                target.append(r"\addcontentsline{toc}{subsection}{" + pdf_title + r"}")
            i += 1
            continue

        if stripped.startswith("#### "):
            heading = stripped[5:].strip()
            h_tex = format_inline(heading, lang)
            target.append(r"\jsvprefacesubsubheading{" + h_tex + r"}")
            i += 1
            continue

        # Blockquote
        if stripped.startswith("> "):
            bq_lines = []
            while i < n and lines[i].strip().startswith(">"):
                bq_lines.append(lines[i].strip()[1:].strip())
                i += 1
            is_shloka = any(k in x for x in bq_lines for k in ("वेदः करतले", "करतले यस्य", "Because the Veda", "जिनके हाथ"))
            if is_shloka:
                target.append(r"\begin{jsvquote}[center]")
                target.append(" \\\\\n".join(format_inline(x, lang) for x in bq_lines))
                target.append(r"\end{jsvquote}")
            else:
                target.append(r"\begin{jsvcallout}")
                target.append(" ".join(format_inline(x, lang) for x in bq_lines))
                target.append(r"\end{jsvcallout}")
            continue

        # Markdown Table
        if stripped.startswith("|") and i + 1 < n and re.match(r"^\s*\|[\s:\-|]+\|\s*$", lines[i + 1]):
            header_cells = [c.strip() for c in stripped.strip("|").split("|")]
            i += 2
            rows = []
            while i < n and lines[i].strip().startswith("|"):
                row_cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                rows.append(row_cells)
                i += 1

            col_spec = get_table_col_specs(header_cells, is_book)
            hdr_tex = " & ".join(r"\textbf{" + format_inline(h, lang, in_table=True) + r"}" for h in header_cells) + r" \\"
            cont_label = "Continued..." if lang == "en" else "क्रमशः..."
            target.append(r"\begin{center}")
            target.append(r"{\small\setlength{\tabcolsep}{4pt}\renewcommand{\arraystretch}{1.26}")
            target.append(r"\begin{longtable}{" + col_spec + r"}")
            target.append(r"\toprule")
            target.append(hdr_tex)
            target.append(r"\midrule\endfirsthead")
            target.append(r"\toprule")
            target.append(hdr_tex)
            target.append(r"\midrule\endhead")
            target.append(r"\midrule\multicolumn{" + str(len(header_cells)) + r"}{r}{\footnotesize\textit{" + escape_and_wrap(cont_label, lang) + r"}} \\\endfoot")
            target.append(r"\bottomrule\endlastfoot")
            for r_idx, row in enumerate(rows):
                cells_tex = [format_inline(c, lang, in_table=True) for c in row]
                target.append(" & ".join(cells_tex) + r" \\")
                if r_idx < len(rows) - 1:
                    target.append(r"\arrayrulecolor{black!15}\midrule\arrayrulecolor{black}")
            target.append(r"\end{longtable}")
            target.append(r"}")
            target.append(r"\end{center}")
            continue

        # Lists
        if re.match(r"^(\d+\.|\-)\s+", stripped):
            def parse_list(idx: int, base_indent: int) -> tuple[list[str], int]:
                first_str = lines[idx].strip()
                is_ordered = bool(re.match(r"^\d+\.\s+", first_str))
                env = "enumerate" if is_ordered else "itemize"
                buf = [rf"\begin{{{env}}}[leftmargin=1.5em, itemsep=0.25em, topsep=0.35em]"]

                while idx < n:
                    cur = lines[idx]
                    cur_s = cur.strip()
                    if not cur_s:
                        if idx + 1 < n and re.match(r"^\s*(\d+\.|\-)\s+", lines[idx + 1]):
                            idx += 1
                            continue
                        break
                    indent = len(cur) - len(cur.lstrip(" "))
                    if indent < base_indent:
                        break
                    if indent > base_indent and re.match(r"^(\d+\.|\-)\s+", cur_s):
                        nested, idx = parse_list(idx, indent)
                        buf.extend(nested)
                        continue
                    m_item = re.match(r"^(?:\d+\.|\-)\s+(.*)$", cur_s)
                    if not m_item:
                        break
                    cur_is_ord = bool(re.match(r"^\d+\.\s+", cur_s))
                    if cur_is_ord != is_ordered:
                        break
                    buf.append(r"\item " + format_inline(m_item.group(1), lang))
                    idx += 1

                buf.append(rf"\end{{{env}}}")
                return buf, idx

            lst_lines, i = parse_list(i, len(line) - len(line.lstrip(" ")))
            target.extend(lst_lines)
            continue

        if not stripped:
            i += 1
            continue

        # Paragraph
        para_lines = []
        while i < n:
            cur = lines[i].strip()
            if not cur or cur.startswith("#") or cur.startswith(">") or cur.startswith("|") or cur == "---" or re.match(r"^(\d+\.|\-)\s+", cur):
                break
            para_lines.append(cur)
            i += 1
        target.append(format_inline(" ".join(para_lines), lang) + "\n")

    return "\n".join(x for x in front_out if x != ""), "\n".join(x for x in bib_out if x != "")


def parse_foreword_to_latex(md_text: str, lang: str = "en") -> str:
    """Parse docs/FOREWORD.md into LaTeX suitable for the book's frontmatter."""
    lines = md_text.splitlines()
    out = []
    i = 0
    n = len(lines)
    while i < n:
        line = lines[i]
        stripped = line.strip()
        if not stripped or stripped.startswith("# "):
            i += 1
            continue
        if stripped in ("<!-- pagebreak -->", "\\clearpage", "\\newpage"):
            out.append(r"\clearpage")
            i += 1
            continue
        if stripped.startswith("### "):
            out.append(r"\jsvprefacesubheading{" + format_inline(stripped[4:].strip(), lang) + r"}")
            i += 1
            continue
        if stripped.startswith("> "):
            bq_lines = []
            while i < n and lines[i].strip().startswith(">"):
                bq_lines.append(lines[i].strip()[1:].strip())
                i += 1
            out.append(r"\begin{jsvquote}[center]")
            out.append(" \\\\\n".join(format_inline(x, lang) for x in bq_lines))
            out.append(r"\end{jsvquote}")
            continue
        para = []
        while i < n:
            raw = lines[i]
            cur = raw.strip()
            if not cur or cur.startswith("#") or cur.startswith(">"):
                break
            has_br = raw.endswith("  ")
            para.append((cur, has_br))
            i += 1
        buf = []
        for idx, (seg, has_br) in enumerate(para):
            buf.append(format_inline(seg, lang) + (r" \\" if has_br and idx < len(para) - 1 else ""))
        out.append(" ".join(buf) + "\n")
    return "\n".join(out)


def build_latex_document(front_tex: str, bib_tex: str, lang: str, is_book: bool) -> str:
    """Wrap parsed LaTeX bodies in the Jaimineeya book/A4 preamble matching repo templates."""
    if is_book:
        docclass = r"\documentclass[10.5pt, openany, twoside]{book}"
        geom = r"""\usepackage[
  paperwidth=180mm,
  paperheight=228mm,
  twoside,
  inner=18mm,
  outer=15mm,
  top=19mm,
  bottom=19mm,
  headheight=20pt,
  headsep=12pt,
  includehead,
  includefoot
]{geometry}"""
        fancy_hdr = r"""\fancyhead[LE,RO]{\thepage}
\fancyhead[LO,RE]{\footnotesize\leftmark}"""
    else:
        docclass = r"\documentclass[11pt, a4paper, portrait, openany, oneside]{book}"
        geom = r"""\usepackage[
  a4paper,
  portrait,
  left=18mm,
  right=18mm,
  top=20mm,
  bottom=20mm,
  headheight=20pt,
  headsep=12pt,
  includehead,
  includefoot
]{geometry}"""
        fancy_hdr = r"""\fancyhead[L]{\footnotesize\leftmark}
\fancyhead[R]{\thepage}"""

    if lang == "en":
        font_setup = rf"""\setmainfont[Ligatures=TeX]{{Noto Serif}}
\setsansfont[Ligatures=TeX]{{Noto Sans}}
\setmonofont[Scale=0.86]{{Noto Sans Mono}}
\newfontfamily\devafont[Scale=1.16, Script=Devanagari, Renderer=Harfbuzz, Path={FONTS_DIR}, BoldFont=AdishilaVedicBold.ttf]{{AdishilaVedic.ttf}}
\newfontfamily\headerfont[Scale=1.12, Ligatures=TeX]{{Noto Serif}}
\newcommand{{\contentsheading}}{{Contents}}
\newcommand{{\pdftitletext}}{{Jaiminiya Samaveda Sangrahah — Preface (Draft)}}
\newcommand{{\subtitlelabel}}{{Preface (Draft) · Two-Volume Edition}}
\newcommand{{\publabel}}{{Published by Ārṣa Vidyā Vedapāṭhaśālā, Kodunthirapully, Palakkad, Kerala · 2026}}"""
    else:
        font_setup = rf"""\setmainfont[Scale=1.02, Script=Devanagari, Renderer=Harfbuzz, Path={FONTS_DIR}, AutoFakeBold=1.8, AutoFakeSlant=0.18]{{NotoSerifDevanagari-Regular.ttf}}
\newfontfamily\devafont[Scale=1.12, Script=Devanagari, Renderer=Harfbuzz, Path={FONTS_DIR}, BoldFont=AdishilaVedicBold.ttf]{{AdishilaVedic.ttf}}
\newfontfamily\latinfont[Scale=0.95, Ligatures=TeX]{{Noto Serif}}
\setmonofont[Scale=0.84]{{Noto Sans Mono}}
\newfontfamily\headerfont[Scale=1.05, Script=Devanagari, Renderer=Harfbuzz, Path={FONTS_DIR}]{{AdishilaVedicBold.ttf}}
\newcommand{{\contentsheading}}{{अनुक्रमणिका}}
\newcommand{{\pdftitletext}}{{जैमिनीय सामवेद संग्रहः — प्राक्कथन (प्रारूप)}}
\newcommand{{\subtitlelabel}}{{प्राक्कथन (प्रारूप) · द्वि-खण्डीय संस्करण}}
\newcommand{{\publabel}}{{प्रकाशकः — आर्ष विद्या वेदपाठशाला, कोडुन्तिरपुळ्ळि, पालक्काड्, केरळम् · २०२६}}"""

    vol_lines = (
        r"\textbf{Volume I:} {\devafont जैमिनीयसामवेदः — संहिता आरण्यकम् च (तलवकारशाखा-प्रकृति भागः)}\\[0.35em]"
        "\n"
        r"\textbf{Volume II:} {\devafont जैमिनीयसामवेदः — ऋक् – पूर्वार्चिकम् उत्तरार्चिकम् च (तलवकारशाखा)}"
        if lang == "en"
        else
        r"\textbf{प्रथम खण्ड:} \textit{जैमिनीयसामवेदः — संहिता आरण्यकम् च (तलवकारशाखा-प्रकृति भागः)}\\[0.35em]"
        "\n"
        r"\textbf{द्वितीय खण्ड:} \textit{जैमिनीयसामवेदः — ऋक् – पूर्वार्चिकम् उत्तरार्चिकम् च (तलवकारशाखा)}"
    )

    return rf"""{docclass}

\usepackage{{fontspec}}
\usepackage{{etoolbox}}
\usepackage[dvipsnames]{{xcolor}}
\usepackage{{colortbl}}
\usepackage{{booktabs}}
\usepackage{{longtable}}
\usepackage{{array}}
\usepackage{{enumitem}}
\usepackage{{fancyhdr}}
\usepackage{{setspace}}
\usepackage{{titlesec}}
\usepackage{{mdframed}}
\usepackage{{tikz}}
\usepackage{{eso-pic}}
\usepackage{{bbding}}
\usepackage[titles]{{tocloft}}
\usepackage[stretch=15, shrink=15]{{microtype}}

% --- COLOR PALETTE (Matching Book Templates) ---
\definecolor{{AccentBlue}}{{HTML}}{{1565C0}}
\definecolor{{AccentBrown}}{{HTML}}{{6B2D0C}}
\definecolor{{SwaraRed}}{{HTML}}{{C62828}}
\definecolor{{vedicmaroon}}{{RGB}}{{128, 20, 30}}
\definecolor{{CalloutBg}}{{HTML}}{{FDF6E7}}
\definecolor{{CalloutBorder}}{{HTML}}{{B45309}}

% --- FONTS ---
{font_setup}

% --- GEOMETRY ---
{geom}

\setstretch{{1.36}}
\setlength{{\parindent}}{{0pt}}
\setlength{{\parskip}}{{0.52em}}
\hyphenpenalty=10000
\exhyphenpenalty=10000
\setlength{{\emergencystretch}}{{3em}}
\tolerance=800
\setcounter{{tocdepth}}{{2}}
\renewcommand{{\cftsecpagefont}}{{\normalfont}}
\renewcommand{{\cftsubsecpagefont}}{{\normalfont}}

% --- HEADINGS ---
\newcommand{{\jsvprefaceheading}}[1]{{%
  \par\vspace{{12pt}}\noindent{{\Large\bfseries\color{{AccentBrown}}#1}}\par\vspace{{4pt}}%
}}
\newcommand{{\jsvprefacesubheading}}[1]{{%
  \par\vspace{{9pt}}\noindent{{\large\bfseries\color{{AccentBrown}}#1}}\par\vspace{{3pt}}%
}}
\newcommand{{\jsvprefacesubsubheading}}[1]{{%
  \par\vspace{{7pt}}\noindent{{\normalsize\bfseries\color{{SwaraRed}}#1}}\par\vspace{{2pt}}%
}}

% --- CALLOUT & SHLOKA ENVIRONMENTS ---
\newmdenv[
  backgroundcolor=CalloutBg,
  linecolor=CalloutBorder,
  linewidth=2.5pt,
  topline=false,
  rightline=false,
  bottomline=false,
  innertopmargin=8pt,
  innerbottommargin=8pt,
  innerleftmargin=12pt,
  innerrightmargin=10pt,
  skipabove=8pt,
  skipbelow=8pt
]{{jsvcallout}}

\newenvironment{{jsvquote}}[1][]{{%
  \begin{{jsvcallout}}
  \ifstrequal{{#1}}{{center}}{{\centering}}{{}}
}}{{%
  \end{{jsvcallout}}
}}

% --- RUNNING HEADERS & FOOTERS ---
\pagestyle{{fancy}}
\fancyhf{{}}
{fancy_hdr}
\fancyfoot[C]{{\footnotesize\textcolor{{black!65}}{{jaimineeyasamavedam.org}}}}
\renewcommand{{\headrulewidth}}{{0.4pt}}
\renewcommand{{\footrulewidth}}{{0.4pt}}

\usepackage{{hyperref}}
\usepackage{{bookmark}}
\hypersetup{{
  colorlinks=true,
  linkcolor=AccentBrown,
  urlcolor=AccentBlue,
  pdftitle={{\pdftitletext}},
  pdfpagemode=UseOutlines
}}

% --- DECORATIVE DAISY PAGE BORDER (Matching Book Templates) ---
\newcommand{{\jsvdaisy}}{{{{\color{{vedicmaroon}}\SixFlowerRemovedOpenPetal}}}}
\newsavebox{{\jsvpageborderbox}}
\AtBeginDocument{{%
  \sbox{{\jsvpageborderbox}}{{%
    \begin{{tikzpicture}}
      \useasboundingbox (0,0) rectangle (\paperwidth, \paperheight);
      \coordinate (BL) at (10mm, 12mm);
      \coordinate (BR) at (\dimexpr\paperwidth-10mm\relax, 12mm);
      \coordinate (TL) at (10mm, \dimexpr\paperheight-10mm\relax);
      \coordinate (TR) at (\dimexpr\paperwidth-10mm\relax, \dimexpr\paperheight-10mm\relax);
      \pgfmathsetmacro{{\targetpitch}}{{4.0}}
      \pgfmathsetmacro{{\totalW}}{{\paperwidth/1mm - 20}}
      \pgfmathsetmacro{{\totalH}}{{\paperheight/1mm - 22}}
      \pgfmathtruncatemacro{{\N}}{{round(\totalW / \targetpitch)}}
      \pgfmathtruncatemacro{{\M}}{{round(\totalH / \targetpitch)}}
      \foreach \k in {{0,...,\N}} {{
        \path (BL) -- (BR) coordinate[pos=\k/\N] (B\k);
        \node[anchor=center, inner sep=0, outer sep=0] at (B\k) {{\jsvdaisy}};
        \path (TL) -- (TR) coordinate[pos=\k/\N] (T\k);
        \node[anchor=center, inner sep=0, outer sep=0] at (T\k) {{\jsvdaisy}};
      }}
      \pgfmathtruncatemacro{{\MminusOne}}{{\M - 1}}
      \foreach \j in {{1,...,\MminusOne}} {{
        \path (BL) -- (TL) coordinate[pos=\j/\M] (L\j);
        \node[anchor=center, inner sep=0, outer sep=0] at (L\j) {{\jsvdaisy}};
        \path (BR) -- (TR) coordinate[pos=\j/\M] (R\j);
        \node[anchor=center, inner sep=0, outer sep=0] at (R\j) {{\jsvdaisy}};
      }}
    \end{{tikzpicture}}%
  }}%
}}
\AddToShipoutPictureBG{{%
  \AtPageLowerLeft{{\usebox{{\jsvpageborderbox}}}}%
}}

\begin{{document}}
\frontmatter

\begin{{titlepage}}
  \thispagestyle{{empty}}
  \begin{{singlespace}}
  \begin{{center}}
    \vspace*{{0.4cm}}
    {{\devafont\small
      ॥ श्रीः ॥\\[0.3em]
      ॥ श्रीमते जैमिन्याचार्याय नमः ॥\qquad ॥ श्रीतलवकार गुरवे नमः ॥\\[0.3em]
      ॥ श्रीगुरुभ्यो नमः ॥\par}}
    \vspace{{\fill}}
    {{\devafont\fontsize{{26pt}}{{32pt}}\selectfont\bfseries\color{{AccentBrown}} जैमिनीयसामवेदः\par}}
    \vskip 0.5em
    {{\Large\bfseries \subtitlelabel\par}}
    \vskip 1.4em
    \begin{{minipage}}{{0.86\textwidth}}
      \centering\small
      {vol_lines}
    \end{{minipage}}
    \vspace{{\fill}}
    \vspace{{\fill}}
    {{\small \publabel\par}}
    \vspace*{{0.4cm}}
  \end{{center}}
  \end{{singlespace}}
\end{{titlepage}}

\renewcommand{{\contentsname}}{{\contentsheading}}
{{\setstretch{{1.15}}\tableofcontents}}
\clearpage

{front_tex}

{bib_tex}

\vspace{{1.5em}}
\begin{{center}}
  {{\devafont\bfseries\color{{AccentBrown}} ॥ आर्ष विद्या वेदपाठशाला, कोडुन्तिरपुळ्ळि, पालक्काड्, केरळम् — २०२६ ॥}}
\end{{center}}

\end{{document}}
"""


def compile_tex(tex_path: Path, pdf_dest: Path) -> bool:
    """Run lualatex twice to resolve TOC and bookmarks, then copy PDF to dest."""
    for pass_num in (1, 2):
        proc = subprocess.run(
            ["lualatex", "--interaction=nonstopmode", tex_path.name],
            cwd=str(tex_path.parent),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if proc.returncode != 0 and pass_num == 2:
            print(f"[ERROR] lualatex failed for {tex_path.name} (code {proc.returncode})")
            print("\n".join(proc.stdout.splitlines()[-35:]))
            return False

    built_pdf = tex_path.with_suffix(".pdf")
    if not built_pdf.exists():
        print(f"[ERROR] PDF not produced: {built_pdf}")
        return False
    shutil.copyfile(built_pdf, pdf_dest)
    print(f"[SUCCESS] {pdf_dest.relative_to(ROOT_DIR)} ({pdf_dest.stat().st_size:,} bytes)")
    return True


def main():
    parser = argparse.ArgumentParser(description="Build A4 and B5 Crown PDFs for the Preface")
    parser.add_argument("--en-only", action="store_true", help="Build English PDFs only")
    args = parser.parse_args()

    BUILD_DIR.mkdir(parents=True, exist_ok=True)
    PARTIALS_DIR.mkdir(parents=True, exist_ok=True)

    jobs = [
        ("en", DOCS_DIR / "PREFACE_DRAFT_.md", False, DOCS_DIR / "PREFACE_DRAFT_A4.pdf", "PREFACE_DRAFT_A4.tex"),
        ("en", DOCS_DIR / "PREFACE_DRAFT_.md", True, DOCS_DIR / "PREFACE_DRAFT_Book_B5_Crown.pdf", "PREFACE_DRAFT_Book_B5_Crown.tex"),
    ]
    if not args.en_only:
        jobs.extend([
            ("hi", DOCS_DIR / "PREFACE_DRAFT_HI.md", False, DOCS_DIR / "PREFACE_DRAFT_HI_A4.pdf", "PREFACE_DRAFT_HI_A4.tex"),
            ("hi", DOCS_DIR / "PREFACE_DRAFT_HI.md", True, DOCS_DIR / "PREFACE_DRAFT_HI_Book_B5_Crown.pdf", "PREFACE_DRAFT_HI_Book_B5_Crown.tex"),
        ])

    ok = True
    for lang, md_path, is_book, pdf_dest, tex_name in jobs:
        md_text = md_path.read_text(encoding="utf-8")
        front_tex, bib_tex = parse_markdown_to_latex(md_text, lang, is_book)

        suffix = "b5_book" if is_book else "a4"
        (PARTIALS_DIR / f"frontmatter_preface_{lang}_{suffix}.tex").write_text(front_tex, encoding="utf-8")
        (PARTIALS_DIR / f"backmatter_bibliography_{lang}_{suffix}.tex").write_text(bib_tex, encoding="utf-8")

        full_tex = build_latex_document(front_tex, bib_tex, lang, is_book)
        tex_path = BUILD_DIR / tex_name
        tex_path.write_text(full_tex, encoding="utf-8")

        if not compile_tex(tex_path, pdf_dest):
            ok = False

    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
