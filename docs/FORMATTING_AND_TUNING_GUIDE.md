# Jaimineeya Samavedam: Formatting & Tuning Guide

This document is the definitive operational guide for typography, sizing, spacing, and visual geometry across both **PDF (LaTeX)** and **HTML (Web)** generation pipelines for Devanagari, Malayalam, and Grantha.

---

## 1. Devanagari PDF (LaTeX)

### A. Font Families & Sizing
Defined in [`templates/pdf/Devanagari_main.template`](file:///c:/Users/sekha/OneDrive/Documents/GitHub/jaimineeyasamavedam/templates/pdf/Devanagari_main.template):

| Target | Parameter / Macro | Location | Current Value | Description |
| :--- | :--- | :--- | :--- | :--- |
| **Document Base** | `\documentclass[12pt, a4paper, openany]{book}` | Line 1 | `12pt` | Base size for all LaTeX calculations. |
| **Main & Mantra Font (Standard)** | `\setmainfont[Scale=1.35...]` / `\devafont` | Lines 64–75 | `Scale=1.35` (~`16.2pt`) | Primary Sanskrit / Devanagari chant text (`AdishilaVedic.ttf`). |
| **Main & Mantra Font (20pt Flow)** | `\devafont[Scale=1.68, AutoFakeBold=1.18...]` | Flow configs | `Scale=1.68` (**20.16 pt**)| High-legibility 20pt chanting text with subtle bold weight (`AdishilaVedic.ttf`). |
| **Section Headers (Standard)** | `\newfontfamily\headerfont[Scale=1.45...]` | Lines 66, 73 | `Scale=1.45` (~`17.4pt`) | Bold titles for Parva, Kanda, and Samam headings. |
| **Section Headers (20pt Flow)** | `\headerfont[Scale=1.79...]` | Flow configs | `Scale=1.79` (**21.48 pt**)| Scaled bold headings for 20pt flow editions (`AdishilaVedicBold.ttf`). |
| **Red Swara Font (Standard)** | `\newfontfamily\smallredfont[Scale=0.95...]` | Lines 67, 74 | `Scale=0.95` (~`11.4pt`) | Red pitch indicators above/below syllables. |
| **Red Swara Font (20pt Flow)** | `\smallredfont[Scale=1.18...]` | Flow configs | `Scale=1.18` (**14.16 pt**)| Scaled swara numbers for 20pt chant text. |
| **Vedic PUA Glyph Font (Standard)**| `\newfontfamily\swarafont[Scale=0.88...]` | Lines 68, 75 | `Scale=0.88` (~`10.5pt`) | Specialized chant glyphs (`JaimineeyaSwara.ttf`). |
| **Vedic PUA Glyph Font (20pt Flow)**| `\newfontfamily\swarafont[Scale=1.10...]` | Flow configs | `Scale=1.10` (**13.20 pt**)| Scaled chant glyphs for 20pt flow editions. |
| **Overhead Arcs (20pt Flow)** | `\arcfontDeva[Scale=1.55...]` | Flow configs | `Scale=1.55` (**18.60 pt**)| Overhead slur and conjunct connecting arcs. |

### B. Vertical Line & Paragraph Rhythm
Defined in [`templates/pdf/Devanagari_main.template`](file:///c:/Users/sekha/OneDrive/Documents/GitHub/jaimineeyasamavedam/templates/pdf/Devanagari_main.template) and [`src/render.py`](file:///c:/Users/sekha/OneDrive/Documents/GitHub/jaimineeyasamavedam/src/render.py):

| Target | Parameter / Macro | Location | Current Value | Tuning Effect |
| :--- | :--- | :--- | :--- | :--- |
| **Inter-line Baseline Stretch** | `\setstretch{2.50}` | `Devanagari_main.template:L95` | `2.50` | Controls distance between lines in a verse. In KPully, swaras are raised above the text; `2.50` ensures that the red swaras of line $N+1$ have clear clearance below line $N$. |
| **Inter-verse Spacing** | `\par\vspace{0.35em}` | `src/render.py` | `0.35em` | Vertical blank space between two verses. |
| **Header-to-Mantra Gap** | `\vspace{0.15em}` | `src/render.py` | `0.15em` | Keeps the Samam header closely tied to its chant text. |
| **Rik-to-Samam Gap** | `\vspace{0.3em}` | `src/render.py` | `0.3em` | Separation between Rik verse and following Samam set. |
| **Page Margins (A4)** | `\usepackage[margin=2.0cm...]{geometry}` | `Devanagari_main.template:L101` | `2.0cm` | Left, right, bottom margins (top is `2.5cm`). |
| **Page Margins (Book Flow)** | `\usepackage[paperwidth=180mm,paperheight=228mm...]{geometry}` | Book template | Inner 18mm, Outer 15mm | Crown Quarto format with balanced binding margin. |

### C. Balanced Running Headers (`fancyhdr`)
Flow editions implement alternating, balanced running headers to provide orientation across long chant chapters:
- **Two-Sided (Book Edition)**:
  - Even pages (verso): `\fancyhead[LE]{\footnotesize\headerfont\thepage\quad\quad\leftmark}` (displays Page Number + Supersection/Parva).
  - Odd pages (recto): `\fancyhead[RO]{\footnotesize\headerfont\rightmark\quad\quad\thepage}` (displays Section/Khanda + Page Number).
- **One-Sided (A4 Flow Edition)**:
  - Header: `\fancyhead[R]{\footnotesize\headerfont\leftmark\enspace---\enspace\rightmark\quad\quad\thepage}` (displays `[Supersection] --- [Section]    [Page Number]`).
  - Footer: empty (`\cfoot{}`).

### D. Paragraph-Flowing Footnote Engine (`footmisc`)
Vedic manuscript apparatus often contains numerous short variant readings (e.g., `को.प` for Kodunthirapully, `तो.प` for Togur). Instead of wasting vertical page space with one footnote per line:
- **Flowing Paragraph Mode**: `\usepackage[perpage,para]{footmisc}` gathers footnotes into a continuous paragraph.
- **Tab Separator**: Separated by `\hskip 2.0em plus 1.0em minus 0.5em` between entries rather than commas, preventing ambiguity when footnotes themselves contain internal commas.
- **Swara Breathing Clearance**: `\setlength{\skip\footins}{16pt plus 2pt minus 2pt}` creates essential breathing room between the lowest subscript swaras of the chant text and the `\footnoterule`.
- **Footnote Rule**: Clean horizontal rule (`\footnoterule`) cleanly delimiting text from apparatus.

### E. Horizontal Syllable & Danda Spacing
Defined in `_render_devanagari_mantra_body()` in [`src/render.py`](file:///c:/Users/sekha/OneDrive/Documents/GitHub/jaimineeyasamavedam/src/render.py):

| Target | Code / Macro | Location | Value | Purpose |
| :--- | :--- | :--- | :--- | :--- |
| **Intra-Word Syllables** | `\hskip 0pt plus 1.5pt\allowbreak ` | Line 924 | `0pt` base | Keeps syllables within a chant word tight while providing natural break flexibility. |
| **Multi-Swara Separation** | `\hspace{0.18em} ` | Line 922 | `0.18em` | Gentle breathing room when adjacent syllables have complex swara clusters. |
| **Pre-Danda Spacing** | `\nolinebreak\hspace{0.04em}।` | Line 947 | `0.04em` | Danda follows word with controlled spacing. |
| **Post-Danda Separation** | `\allowbreak\hspace{0.20em} ` | Line 947 | `0.20em` | Clean pause before the next sentence. `\allowbreak` allows clean line breaking at dandas. |
| **Verse Numerals** | `\hspace{0.20em}\mbox{॥ {num} ॥}` | Line 898 | `0.20em` | Standard spaced danda box for the terminal verse number. |

### D. Swara Stacking & Elevation
Defined in [`templates/pdf/Devanagari_main.template`](file:///c:/Users/sekha/OneDrive/Documents/GitHub/jaimineeyasamavedam/templates/pdf/Devanagari_main.template):

| Macro | Location | Elevation | Description |
| :--- | :--- | :--- | :--- |
| `\swarastack{#1}{#2}` (KPully) | Lines 137–141 | `\raisebox{2.35ex}[0pt][0pt]{#2}` | Centers swara `#2` strictly above akshara `#1` with zero horizontal expansion. |
| `\stackunder{#1}{#2}` (Standard) | Lines 146–150 | Standard LaTeX subscript stack | Positions swaras below the akshara base. |
| `\dandaWithArc` (MOD-A1) | Lines 169–176 | Stem at `0.802*dimen0` | Symmetrically balances whitespace and centers arc atop danda. |
| `\modGUnder` (MOD-G) | Lines 190–195 | `\raisebox{-0.18ex}[0pt][0pt]{\hspace{0.22em}\char"E003}` | Lower under-slash positioned at bottom-center of syllable. |
| `\caretWithSwara` (MOD-B) | Lines 201–209 | `\raisebox{2.35ex}[0pt][0pt]` | Positions apex swara exactly on the horizontal swara line atop the caret. |

### E. Repeatable Print Page Breaks (`docs/print_pagebreaks.yaml` & Frontmatter)
Custom page breaks are kept **outside** the canonical `.txt` master files so they survive every rebuild without affecting ASTs, HTML/website output, or Golden Baselines:

1. **Body Text (Volume I & Volume II) — [`docs/print_pagebreaks.yaml`](./print_pagebreaks.yaml):**
   - Loaded automatically by `src/render.py` (`--pagebreaks-config`, defaulting to `docs/print_pagebreaks.yaml`) for Devanāgarī PDFs (`Devanagari_book.template` and `Devanagari_main.template`).
   - Add entries under `all`, `samhita_aranyakam` (Volume I), `purvarchikam_uttararchikam` (Volume II), or individual corpus keys (`samhita`, `aaranam`, `purvarchikam`, `uttararchikam`):
     - `before_sections`: Globally unique `"<supersection_key>_<section_key>"` (e.g., `"supersection_1_section_3"` — inserts `\clearpage` before that *Khaṇḍa*, even in `--flow` mode).
     - `before_subsections`: Globally unique `"<supersection_key>_<section_key>_<subsection_key>"` (e.g., `"supersection_1_section_2_subsection_5"` — inserts `\clearpage` before that *SubSection*).
     - `before_rik_ids`: List of `rik_id` numbers (e.g., `[105, 250]`). *(Note: in Sāmam editions, every Sāmam sharing that `rik_id` will break, so prefer `before_sections` / `before_subsections` for single-point breaks in Volume I.)*
2. **Foreword & Preface — [`docs/FOREWORD.md`](./FOREWORD.md) & [`docs/PREFACE_DRAFT_.md`](./PREFACE_DRAFT_.md):**
   - Insert `[PAGEBREAK]` or `<!-- pagebreak -->` (or `\clearpage` / `\newpage`) on its own line immediately before the heading or paragraph where the new page should start (`scripts/build_preface_pdfs.py` emits `\clearpage`).

---

## 2. Devanagari HTML (Web)

Defined in [`templates/html/Devanagari_main_html.template`](file:///c:/Users/sekha/OneDrive/Documents/GitHub/jaimineeyasamavedam/templates/html/Devanagari_main_html.template):

### A. Root & Base Sizing
- `body`: `font-size: 16px;` (Line 64)
- `.sanskrit-text`: `font-size: 1.2rem;` (`19.2px`, Line 79)
- `.sanskrit-large`: `font-size: 1.4rem;` (`22.4px`, Line 82)

### B. Mantra Words & Ruby Akshara
- `.mantra-text`: `font-size: 1.5rem;` (`24px`, Line 300)
- `.akshara-base`, `rb.akshara-base`: `font-size: 1.5rem;` (`24px`, Line 307)
- `rt.swara-above`: `font-size: 0.80rem;` (`12.8px`, Line 345), `transform: translateY(0.1em)`
- `.swara-text` (fallback text row): `font-size: 0.80rem;` (Line 340)
- `.danda`: `font-size: 1.5rem;` (Line 360), `margin: 0 0.15em;`
- `.verse-num`: `font-size: 1.4rem;` (Line 370)

### C. Micro-Modifiers (`.swara-mod`)
- `.swara-mod.mod-a` (slur arc): `font-size: 0.60em;`, `top: -0.85em;`, `left: 100%; transform: translateX(-40%);`
- `.swara-mod.mod-a1` (arc over danda): `font-size: 0.60em;`, `top: -0.85em;`, `left: 100%; transform: translateX(-20%);`
- `.swara-mod.mod-a2` (overhead center arc): `font-size: 0.60em;`, `top: -0.85em;`, `left: 50%; transform: translateX(-50%);`
- `.swara-mod.mod-c` (shoulder dot): `font-size: 0.65em;`, `left: 100%; transform: translateX(-0.15em);`

---

## 3. Malayalam PDF & HTML Reference

### A. PDF (`templates/pdf/Malayalam_main.template`)
- `\documentclass[12pt, a4paper]{book}`
- `\setstretch{2.15}` (Malayalam baseline stretch)
- `Scale=1.15` for `Aksharamukha-Malayalam` / `JaimineeyaMalayalam.ttf`
- `\swarastack`: `\raisebox{2.35ex}[0pt][0pt]{#2}`
- Intra-word syllable rule (`src/render.py`): `\hskip 0pt plus 1.5pt\allowbreak `

### B. HTML (`templates/html/Malayalam_main_html.template`)
- `.swara-mod.mod-a1` (arc over danda): `transform: translateX(-20%);` (synchronized with Malayalam script danda geometry).

---

## 4. Quick Tuning Cheat Sheet

| I want to change... | File | Line / Location | Parameter to edit |
| :--- | :--- | :--- | :--- |
| **Line spacing between lines in a verse (PDF)** | `templates/pdf/Devanagari_main.template` | Line 95 | `\setstretch{...}` (increase if swaras touch line above) |
| **Devanagari Mantra Font Size (PDF)** | `templates/pdf/Devanagari_main.template` | Lines 64, 71 | `\setmainfont[Scale=...]`, `\devafont[Scale=...]` |
| **Red Swara Font Size (PDF)** | `templates/pdf/Devanagari_main.template` | Lines 67, 74 | `\smallredfont[Scale=...]` |
| **Devanagari Mantra Font Size (HTML)** | `templates/html/Devanagari_main_html.template` | Line 300 | `.mantra-text { font-size: ... }` |
| **Red Swara Font Size (HTML)** | `templates/html/Devanagari_main_html.template` | Line 345 | `rt.swara-above { font-size: ... }` |
| **Space between word and danda (PDF)** | `src/render.py` | Mantra Body | `\hspace{0.04em}।` |
| **Space after danda before next sentence (PDF)** | `src/render.py` | Mantra Body | `\allowbreak\hspace{0.20em}{}` |
| **Space between verses (PDF)** | `src/render.py` | Verse Delimiter | `\par\vspace{...}` |
| **Arc position over danda (HTML)** | `templates/html/Devanagari_main_html.template` | Line 398 | `.swara-mod.mod-a1 { transform: translateX(...) }` |

---

## 5. Swara Modifier & Font Synchronization Protocol

> [!IMPORTANT]
> **Mandatory Geometric Parity Across Templates & Fonts**:
> When modifying swara modifier styling (e.g. overhead slur arcs, danda arcs, carets, horizontal offsets, stacking heights) in:
> 1. The **Curation Tool preview** (`Malayalam_JSV/curation_tool/static/style.css`), **OR**
> 2. The **production Kodunthirapully (KPully) HTML templates** (`templates/html/Devanagari_main_html.template` and `templates/html/Malayalam_main_html.template` for generated files like `Samhita_kpully_Devanagari.html` and `Samam_kpully_Malayalam.html`),
> 
> **You MUST synchronize the font glyph geometry as well**:
> - Adjust the matching vector contour coordinates in [`scripts/build_swara_font.py`](file:///c:/Users/sekha/OneDrive/Documents/GitHub/jaimineeyasamavedam/scripts/build_swara_font.py).
> - Rebuild the standalone OpenType/TrueType font binaries:
>   ```powershell
>   python scripts/build_swara_font.py
>   ```
> - This updates `fonts/JaimineeyaSwara.ttf` and guarantees that printed PDFs, web readers, and live curation previews stay in identical geometric alignment.
