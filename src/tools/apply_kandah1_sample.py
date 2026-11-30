#!/usr/bin/env python3
"""
Populate the Agneyam Kandah 1 (KSV #1-#10) comparison sample in
data/corpora/bhashyam/sayana_bhashyam.json with:
  - wilson_meaning: cleaned H.H. Wilson (after Sayana) for RV-parallel KSV #1-#9
  - literal_meaning: Sayana/Padapatha-grounded literal English for KSV #1-#10
  - sanskrit_bhashya for KSV #10 (cleaned from Wikisource Samaveda Sayana Bhashya Vol 1, pp. 109-110)
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BHASHYAM_PATH = ROOT / "data" / "corpora" / "bhashyam" / "sayana_bhashyam.json"

KANDAH1_SAMPLE = {
    "1": {
        "wilson_meaning": (
            "Come, Agni, to the (sacrificial) food: being lauded, (come) to convey "
            "the oblation (to the gods): sit down as the ministrant priest upon the sacred grass."
        ),
        "literal_meaning": (
            "O Agni, come (ā yāhi) for the partaking of the oblations (vītaye); "
            "being praised (gṛṇānaḥ), come to offer the oblations to the gods (havyadātaye); "
            "as the invoker (hotā), sit down (ni ṣatsi) upon the strewn sacred grass (barhiṣi)."
        ),
    },
    "2": {
        "wilson_meaning": (
            "Thou, Agni, hast been appointed by the gods, the ministrant for men, "
            "the descendants of Manu, at all sacrifices."
        ),
        "literal_meaning": (
            "O Agni, you are the invoker/performer (hotā) of all sacrifices (viśveṣām yajñānām); "
            "for you have been established (hitaḥ) by the gods (devebhiḥ) among the human race "
            "/ sacrificers descended from Manu (mānuṣe jane)."
        ),
    },
    "3": {
        "wilson_meaning": (
            "We select Agni, the messenger of the gods, their invoker, "
            "the possessor of all riches, the perfecter of this rite."
        ),
        "literal_meaning": (
            "We choose/worship (vṛṇīmahe) Agni as the messenger of the gods (dūtam), "
            "the invoker of the gods (hotāram), possessor of all wealth (viśvavedasam), "
            "and the skilful performer/wise director (sukratum) of this sacrifice (asya yajñasya)."
        ),
    },
    "4": {
        "wilson_meaning": (
            "May Agni, propitiated by praise, desirous of (sacrificial) affluence, "
            "kindled, bright, and fed with burnt-offerings, destroy all adversaries."
        ),
        "literal_meaning": (
            "Being praised with eulogy (vipanyayā) and desiring wealth for his worshippers "
            "or oblations for himself (dravinasyaḥ), may Agni — well-kindled (samiddhaḥ), "
            "resplendent (śukraḥ), and fed with oblations (āhutaḥ) — thoroughly smite "
            "obscuring foes and demons (vṛtrāṇi jaṅghanat)."
        ),
    },
    "5": {
        "wilson_meaning": (
            "I praise Agni, your most beloved guest, dear to a friend, "
            "who brings wealth as a chariot."
        ),
        "literal_meaning": (
            "O sacrificers, I (Kāvya Uśanā) praise (stuṣe) for the accomplishment of your rite "
            "your dearest guest (preṣṭham vaḥ atithim), beloved like a friend (mitram iva priyam), "
            "O Agni, who like a chariot (ratham na) is the winner/source of wealth (vedyam)."
        ),
    },
    "6": {
        "wilson_meaning": (
            "Agni, do thou protect us by great wealth from every niggard and mortal foe."
        ),
        "literal_meaning": (
            "O Agni, protect us (pāhi naḥ) with great honours or abundant riches (mahobhiḥ) "
            "from every non-giving enemy (viśvasyāḥ arāteḥ), and also (uta) from the hatred/hostility "
            "of a mortal foe (dviṣaḥ martyasya)."
        ),
    },
    "7": {
        "wilson_meaning": (
            "Come, Agni, that I may address to thee other praises in this manner: "
            "augment with these libations."
        ),
        "literal_meaning": (
            "O Agni, come (ā ihi); indeed (u) may I recite well (su bravāṇi) to you (te) "
            "such other praises (itthā itarāḥ giraḥ — unlike those spoken by the Asuras); "
            "and having come, grow strong (vardhāse) with these Soma-drops (ebhiḥ indubhiḥ)."
        ),
    },
    "8": {
        "wilson_meaning": (
            "Vatsa, by the praise that seeks to propitiate thee, Agni, "
            "would draw thy thought from the supreme assembly (of the gods)."
        ),
        "literal_meaning": (
            "O Agni, may the seer Vatsa (vatsaḥ) draw your mind (te manaḥ ā yamat) "
            "even from the highest common abode / heaven (paramāt cit sadhasthāt), "
            "with a song of praise that longs for you (tvām kāmayā girā)."
        ),
    },
    "9": {
        "wilson_meaning": (
            "The sage, Atharvan, extracted thee from upon the lotus-leaf, "
            "the head, the support of the universe."
        ),
        "literal_meaning": (
            "O Agni, the seer Atharvan churned you forth (nir amanthata) from the lotus-leaf "
            "(puṣkarāt adhi), which is the head/summit (mūrdhnaḥ) and supporter of the whole world "
            "bearing the sacrifice (viśvasya vāghataḥ)."
        ),
    },
    "10": {
        "sanskrit_bhashya": (
            "अग्ने विवस्वदित्येषा तु बह्वृचैर्नाम्नाता, तथाप्यस्याः छन्दोदेवते पूर्ववद्विज्ञेये, "
            "ऋषिस्तु वामदेव इति ग्रन्थान्तरादवगतः ॥\n\n"
            "हे 'अग्ने' त्वम् 'अस्मभ्यम्' अस्माकं 'महे ऊतये' महते रक्षणाय "
            "[अव रक्षणे इति धातोः ऊतियूतिजूतिसातिहेतिकीर्तयश्च (पा. ३.३.९७) इति सूत्रेण निपातितं रूपम्] "
            "'विवस्वत्' स्वर्गादिलोकेषु विशेषेण निवासस्य हेतुभूतमिदं कर्म 'आभर' सम्पादय । "
            "[हृग्रहोर्भश्छन्दसि इति भत्वम्] 'हि' यस्मात् त्वं 'नः' अस्माकं 'दृशे' दर्शनार्थं "
            "'देवः' द्योतमानः 'असि' । [इन्द्रादयो नास्माभिर्दृश्यन्ते, त्वं तु गार्हपत्यादिदेशेऽतिद्योतमानः "
            "प्रत्यक्षेण दृश्यसे तस्मात्त्वां विशेषेण प्रार्थयामहे इत्यभिप्रायः] ॥ १० ॥"
        ),
        "wilson_meaning": "",
        "literal_meaning": (
            "O Agni, bring about/accomplish (ā bhara) for us (asmabhyam) this radiant rite "
            "leading to special dwelling in heaven (vivasvat), for great protection (mahe ūtaye); "
            "for (hi) you are (asi) the luminous god (devaḥ) visible before our eyes (naḥ dṛśe) "
            "— unlike Indra and others who are unseen, you shine visibly in the Gārhapatya and other fires."
        ),
    },
}


def main() -> None:
    data = json.loads(BHASHYAM_PATH.read_text(encoding="utf-8"))
    entries = data.get("entries", {})
    for ksv_id, patch in KANDAH1_SAMPLE.items():
        if ksv_id in entries:
            entries[ksv_id].update(patch)
    data["meta"]["with_sanskrit_bhashya"] = sum(1 for e in entries.values() if e.get("sanskrit_bhashya"))
    data["meta"]["with_wilson_sample"] = sum(1 for e in entries.values() if e.get("wilson_meaning"))
    data["meta"]["with_literal_sample"] = sum(1 for e in entries.values() if e.get("literal_meaning"))
    BHASHYAM_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Updated Kandah 1 sample (KSV #1-#10) in {BHASHYAM_PATH}")


if __name__ == "__main__":
    main()
