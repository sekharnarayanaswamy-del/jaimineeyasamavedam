# Preserving the Jaiminīya Sāmavedam — Volunteer Manuscriptology Briefing

**Formats:**
- **Interactive HTML5 Deck:** [`volunteer_manuscriptology_slides.html`](volunteer_manuscriptology_slides.html) *(open in any browser; use `←`/`→`/`Space`, `G` for grid, `N` for speaker notes, or `Print PDF`)*
- **16:9 PDF Presentation:** [`volunteer_manuscriptology_slides.pdf`](volunteer_manuscriptology_slides.pdf)
- **Editable PowerPoint:** [`volunteer_manuscriptology_slides.pptx`](volunteer_manuscriptology_slides.pptx)

---

## Slide 1 — Title
**जैमिनीय सामवेदः · Digital Repository**  
**Preserving the Jaiminīya Sāmavedam: Where Grantha & Devanagari Manuscriptologists Can Help**

- **Target Tradition:** Jaiminīya (Talavakāra) Śākhā
- **Volunteer Focus:** Grantha & Devanagari Source Inspection, Collation, and Sourcing
- **Contribution Mode:** Textual & Manuscript Collation (No coding required)
- **Repository & Portal:** `jaimineeyasamavedam.org` · `github.com/sekharnarayanaswamy-del/jaimineeyasamavedam`

---

## Slide 2 — Why Jaiminīya Sāmavedam Needs Urgent Preservation
1. **Rarest Sāmaveda Śākhā:** Smaller practitioner base than Kauthuma/Rāṇāyanīya; historically transmitted orally and in **Grantha palm-leaf manuscripts** across Tamil Nadu and Kerala. Revived in Tamil Nadu ~50 years ago at the **Thogur Jaiminīya Sāmaveda Pāṭhaśālā** by Brahmasri Makarabhushanam Iyengar (Guruji), who published Grantha and Devanagari works from Grantha manuscripts.
2. **Kodunthirapully Tradition:** Preserved by Kaveri-delta migrant communities in **Kodunthirapully Agraharam (Palakkad)**, where Brahmasri Sahasranama Iyer hand-wrote Saṃhitā and Āraṇyakam using Malayalam *mantrākṣara* with Grantha *swara* markers.
3. **Three Structural Hurdles:**
   - **Typographical Crisis:** Standard Unicode fonts break on Jaiminīya *Yugma/Ayugma* swaras written below the *mantrākṣara* (*Dhāraṇalakṣaṇa* of Sabhāpati) and swara modifiers (dot, dash, arcs, …) introduced by Brahmasri Sahasranama Iyer.
   - **Metadata Fragmentation:** *Ṛṣi–Devatā–Chandas* (RDC) lived in separate *Anukramaṇī* indices rather than beside the mantras and were never systematically incorporated into the main text, unlike Kauthuma.
   - **Script Silos:** Tamil Nadu relies on Grantha (published by Guruji), Kerala relies on Malayalam, and North Indian students rely on handwritten Devanagari MSS—with no synchronized single source of truth.
- **Key Insight:** Past scholarship (Thogur Patḥaśāla publications in Grantha and Devanagari scripts, W. Caland, Asko Parpola) laid vital foundations, yet no unified, machine-readable, multi-script critical edition existed—until now.

---

## Slide 3 — Methodology: "JSV Digital Repository" (Single Source of Truth)
**6-Stage Staged Corpus Pipeline (`data/corpora/<corpus>/`):**
1. **`01_input/` (Volunteer Touchpoint):** Canonical structured Unicode `.txt` with tags, swaras, and footnote markers (`s1, s2…`).
2. **`02_ast/`:** Hierarchical JSON Abstract Syntax Tree (`SuperSection → Section → SubSection → Ṛk / Sāmam`).
3. **`03_reconciliation/` (Volunteer Touchpoint):** Excel/CSV concordances linking RDC metadata and Kauthuma (KSV) parallels.
4. **`04_canonical/`:** Validated canonical AST merging text, RDC, footnotes, and Sāyaṇa Bhāṣyam.
5. **`05_renders/`:** Automated outputs — LuaLaTeX **PDFs** (A4 & Crown Quarto Book), Interactive **Web/HTML**, and Unicode **TXT** in Devanagari, Grantha, and Malayalam.
6. **`06_reports/` (Volunteer Touchpoint):** Continuity audits, Sandhi diagnostics, RDC mismatch reports, and Bhāṣya coverage reports.

---

## Slide 4 — What Is Digitized & Published Today
- **Saṃhitā (Prakṛti Gāna, ed. 3.40):** 6 Pāṭhas · 59 Khaṇḍas · 722 Ārṣeyam subsections · **1,226 Sāmans**
- **Āraṇyakam (Āraṇya Gāna):** 6 Parvas (Vrata to Aupaniṣada) · 25 Khaṇḍas · 154 subsections · **295 Sāmans** (*1,521 unified Saṃhitā+Āraṇyakam*)
- **Ārcikam (Ṛk Corpus):** 644 Pūrvārcikam + 1,023 Uttarārcikam = **1,667 Ṛks**
- **Sāyaṇa Bhāṣyam & Glosses:** **948 / 954** Saṃhitā+Āraṇyakam Ṛks linked (from Ṛgveda, B. R. Sharma HOS Vol. 57, & Sanskrit Wikisource) + Griffith/Wilson & EN/HI glosses
- **Kodunthirapully Padḥati (Malayalam):** Saṃhitā part is published in Devanagari and Malayalam with `JaimineeyaSwara.ttf`; **only 3 Khaṇḍas** have been checked for correctness against the Malayalam manuscript.
- **Sāma Saṅgrahaḥ:** Sūktamālā, Prayogamālā (Pūrva & Uttara) with ritual procedures (*Aupāsanam, Ātmāropaṇam, Udakaśānti*).

---

## Slide 5 — How Mantras & Jaiminīya Swaras Are Represented
Example from **Āgneya Pāṭha 1.1 · Gautamasya Parkaḥ (`subsection_1`)**:
- **Devanagari (Master):** `ओ(त) ग्ना(त) इ(श) । आ या(थाच्) ही(s1) वा(चा) इ(श) । ता या(टा) इ(श)(s2) ता या(टि) इ(श) ॥ १ ॥` with footnote `s1 - हि`, `s2 - इ(श)`
- **Grantha (Auto-Transliterated):** `𑌓(𑌤) 𑌗𑍍𑌨𑌾(𑌤) 𑌇(𑌶) । 𑌆 𑌯𑌾(𑌥𑌾𑌚𑍍) 𑌹𑍀 𑌵𑌾(𑌚𑌾) 𑌇(𑌶) । 𑌤𑌾 𑌯𑌾(𑌟𑌾) 𑌇(𑌶) 𑌤𑌾 𑌯𑌾(𑌟𑌿) 𑌇(𑌶) ॥ ௧ ॥`
- **Malayalam + Grantha (Kodunthirapully):** `ഓ(𑌤)(·) ഗ്നാ(𑌤) ഇ(𑌶) । ആയാ(𑌥𑌾𑌚𑍍) ഹിവാ(𑌚𑌾) ഇ(𑌶) । താ(·)യാ_(𑌟𑌾)ഇ(𑌶) ॥ 1 ॥`

Color & geometric conventions across PDF and HTML: Black *mantrākṣara*, Sacred Red *swaras* (above in KPully, below in standard), Sky Blue phrasing/melodic modifiers for Kodunthirapully Padḥati. Rendered Grantha via `NotoSerifGrantha` needs direct MS collation because handwritten Grantha MSS with *swara* markings below the *mantrākṣara* pose high-accuracy challenges for automated OCR.

---

## Slide 6 — Seven High-Impact Areas Where Volunteers Help
1. **Grantha Source Collation (Top Priority — Most Urgent: Āraṇyakam within 2 weeks):** Inspect auto-transliterated Grantha Saṃhitā & Āraṇyakam against Grantha palm-leaf MSS (Thogur-1 / Thogur-2) and Thogur/Guruji prints.
2. **Critical Apparatus / *Pāṭhabheda* (Top Priority):** Populate lineage footnotes (`को.प` vs `तो.प`). Currently only **3 / 722** Saṃhitā and **0 / 154** Āraṇyakam subsections have footnotes.
3. **Kodunthirapully Padḥati Validation (Malayalam Helpful):** The Saṃhitā part is published in Devanagari and Malayalam with `JaimineeyaSwara.ttf`, but **only 3 Khaṇḍas** have been checked against the Malayalam manuscript; remaining sections need thorough verification.
4. **Filling Text & Ṛk Gaps:** Supply missing Ṛk texts/metadata in Āraṇyakam & Saṃhitā and help source un-digitized texts.
5. **Sandhi & Scribal Audit:** Adjudicate **249 automated Sandhi flags** (130 High, 119 Medium) in Saṃhitā.
6. **Ṛṣi–Devatā–Chandas (RDC) Reconciliation:** Verify **156 missing** and **164 mismatched** RDC attributions across 1,667 Ārcikam Ṛks.
7. **Rare Texts & Commentaries:** Locate witnesses for the **6 JSV-only Ṛks** lacking Sāyaṇa Bhāṣyam and prepare future corpora (*Ūhagāna*, *Ūhyagāna*, Malayalam Āraṇyakam).

---

## Slide 7 — Deep Dive 1: Grantha Script & Source Collation
- **Current State:** `src/run_grantha_pipeline.py` & `src/grantha/gr_transliterate.py` generate `Samhita_Grantha` and `Aaranam_Grantha` (PDF, HTML, TXT) via automated Devanagari → Grantha transliteration (`aksharamukha`).
- **Most Urgent Priority (Within 2 Weeks — Deadline: Dec 27, 2026):** Validate the published **Āraṇyakam PDFs** against the scanned Grantha manuscripts and mark edits in the Āraṇyakam TXT file:
  - **Scanned Grantha Manuscripts:** [Google Drive Folder](https://drive.google.com/drive/folders/1dkN8Ml1J3CFm-l95iP3XpvdSxPnyPqwB?usp=drive_link)
  - **Published Āraṇyakam PDF (Latest Pipeline Reference):** [Google Drive Folder](https://drive.google.com/drive/folders/1J7PfuqP9pZNMSiCaJwLXQCzJQZW7P-wG?usp=drive_link)
  - **Āraṇyakam TXT (File to Edit for Publishing):** [Google Drive Folder](https://drive.google.com/drive/folders/1c1j1isY0aK4GBKFzop37RvUhTRISfTlb?usp=drive_link)
- **Volunteer Needs:**
  - Review `Samhita_Grantha.html` and `Aaranam_Grantha.html` (and Grantha PDFs) against physical/scanned Grantha palm-leaf MSS (**Thogur-1 / Thogur-2**) and printed Grantha editions.
  - Supply scans or transcriptions of additional Grantha MSS for direct comparison.

---

## Slide 8 — Deep Dive 2: Critical Apparatus (`को.प` vs `तो.प`)
- **Engine Ready:** LuaLaTeX templates use paragraph-flowing footnotes (`\usepackage[perpage,para]{footmisc}`) built specifically for short regional variant readings (`को.प` = Kodunthirapully, `तो.प` = Togur).
- **Content Gap:** Only **3 / 722** Saṃhitā subsections (4 footnotes: `s1–s4`) and **0 / 154** Āraṇyakam subsections currently have footnote entries.
- **Volunteer Task:** Document *pāṭhabheda* (akṣara variants, alternate swaras, stobha differences) across Devanagari and Grantha witnesses with clear source sigla.

---

## Slide 9 — Deep Dive 3: Textual Gaps & New Sources
- **Āraṇyakam (`Aaranam_vargeekaran.json`):** **8** subsections have empty `rik_text` and **23** have empty `rik_metadata` (out of 154 subsections).
- **Saṃhitā (`Samhita_ast.json`):** **10** subsections have empty `rik_metadata` (out of 722 subsections).
- **6 JSV-Only Ṛks:** `JSV-SAM-115, 116, 234` and `JSV-AAR-16, 20, 77` have no Kauthuma parallel; check *Jaiminīya Brāhmaṇa* / *Jaiminīya Upaniṣad Brāhmaṇa* and Grantha/Devanagari commentaries.
- **Upcoming Texts:** Malayalam Āraṇyakam (*"Under Preparation"*), *Ūhagāna*, *Ūhyagāna*, and additional *Prayoga* manuscripts.

---

## Slide 10 — Deep Dive 4: Adjudicating 249 Flagged Sandhi Cases
From `SANDHI_AUDIT_REPORT.md` (722 Saṃhitā subsections audited):
- **119 Medium:** `एङ्ः पदान्तादति (6.1.109)` — missing *pūrvarūpa* (`e/o + a`) in Sāmam chants.
- **101 High:** `मोऽनुस्वारः (8.3.23)` — *anusvāra* before vowel (70 in Sāmam, **31 in Ṛk**).
- **29 High:** `अनुस्वारस्य ययि परसवर्णः (8.4.58)` — *parasavarṇa* before velar (17), dental (9), palatal (3) in Sāmam.
- **Volunteer Role:** Distinguish genuine Sāmagāna musical *vikāra* from OCR/scribal errors using Devanagari & Grantha witnesses (especially the 31 High-Severity Ṛk cases).

---

## Slide 11 — Deep Dive 5: Ṛṣi–Devatā–Chandas (RDC) Reconciliation
> 📌 **Post-It Note:** This track is currently **"Not in scope"** *(deferred to a later phase)*.

From `Rik_RDC_Mismatch_Report.md` (1,667 total Ārcikam Ṛks):
- **Pūrvārcikam (644 Ṛks):** 530 existing JSV RDC · 85 auto-enriched · **29 unmatched** · **164 cross-source mismatches** · 4 low-confidence (< 0.88).
- **Uttarārcikam (1,023 Ṛks):** 0 existing JSV RDC · 896 auto-enriched · **127 unmatched** · **103 low-confidence** (< 0.88).
- **Volunteer Role:** Verify Jaiminīya-specific *Ārṣeyabrāhmaṇa* / *Ārṣānukramaṇī* attributions in Devanagari and Grantha witnesses before canonical lock.

---

## Slide 12 — Simple Volunteer Collaboration Workflow & Immediate Action
1. **Receive Ready Packs:** Rendered **Grantha & Devanagari PDFs / HTMLs**, plus simple plaintext templates for footnotes & variants.
2. **Inspect & Annotate:** Collate against Grantha / Devanagari MSS (Thogur-1 / Thogur-2) or printed books using **handwritten comments** or **updated Unicode text files**, tagging provenance clearly (`तो.प`, `को.प`).
3. **Automated Sync:** Maintainers ingest edits into `01_input/` & `03_reconciliation/`, verify zero structural loss, and publish updated editions on `jaimineeyasamavedam.org`.

**First High-Priority Task (Deadline: Dec 27, 2026):**
- **Āraṇyakam Validation:** Compare the **scanned Grantha manuscripts** ([Grantha MSS Folder](https://drive.google.com/drive/folders/1dkN8Ml1J3CFm-l95iP3XpvdSxPnyPqwB?usp=drive_link)) against the **published Āraṇyakam PDF** reference ([Āraṇyakam PDF Folder](https://drive.google.com/drive/folders/1J7PfuqP9pZNMSiCaJwLXQCzJQZW7P-wG?usp=drive_link)), and record corrections in the **Āraṇyakam TXT** file for publishing ([Āraṇyakam TXT Folder](https://drive.google.com/drive/folders/1c1j1isY0aK4GBKFzop37RvUhTRISfTlb?usp=drive_link)).
