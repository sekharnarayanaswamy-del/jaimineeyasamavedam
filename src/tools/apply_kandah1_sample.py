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
        "literal_meaning_hi": (
            "हे अग्निदेव! हवि के भक्षण के लिए (वीतये) आप आइए (आ याहि); "
            "हमारे द्वारा स्तुति किए जाते हुए (गृणानः), देवताओं को हवि प्रदान करने के लिए (हव्यदातये), "
            "होता (आह्वानकर्ता) बनकर बिछाए हुए कुशा के आसन (बर्हिषि) पर विराजिए (निषत्सि)।"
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
        "literal_meaning_hi": (
            "हे अग्निदेव! आप सात संस्थाओं वाले समस्त यज्ञों (विश्वेषां यज्ञानाम्) के होता "
            "(होम-निष्पादक व देवताओं के आह्वानकर्ता) हैं; क्योंकि मनु से सम्बन्धित मनुष्य-यजमानों में "
            "(मानुषे जने) देवताओं द्वारा (देवेभिः) आप होतृ-पद पर स्थापित किए गए हैं (हितः)।"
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
        "literal_meaning_hi": (
            "हम इस यज्ञकर्म में देवदूत (दूतम्), देवताओं के आह्वानकर्ता (होतारम्), "
            "समस्त ऐश्वर्य से युक्त (विश्ववेदसम्) तथा शोभन कर्म या उत्तम प्रज्ञा वाले (सुक्रतुम्) "
            "अग्निदेव का वरण करते हैं (वृणीमहे)।"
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
        "literal_meaning_hi": (
            "स्तुति द्वारा स्तूयमान (विपन्यया), स्तोताओं के लिए धन अथवा अपने लिए हवि-रूप धन की "
            "कामना करने वाले (द्रविणस्युः), सम्यक् प्रदीप्त (समिद्धः), शुभ्र तेजोमय (शुक्रः) तथा "
            "हवियों से अभिहुत (आहुतः) अग्निदेव आवरणकारी राक्षस आदि शत्रुओं व अन्धकार (वृत्राणि) का "
            "भली-भाँति संहार करें (जङ्घनत्)।"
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
        "literal_meaning_hi": (
            "हे यजमानों! धनदान के कारण आपके अत्यन्त प्रिय (प्रेष्ठम्), अतिथि के समान पूज्य (अतिथिम्), "
            "मित्र के समान प्रिय (मित्रमिव प्रियम्) तथा रथ के समान धन-लाभ कराने वाले (रथं न वेद्यम्) "
            "अग्निदेव की मैं (काव्य उशना) आपके यज्ञकर्म की सिद्धि के लिए स्तुति करता हूँ (स्तुषे)।"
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
        "literal_meaning_hi": (
            "हे अग्निदेव! आप पूजाओं अथवा महान् धनों से (महोभिः) प्रत्येक प्रकार के अदाता शत्रु से "
            "(विश्वस्याः अरातेः) तथा द्वेष करने वाले मर्त्य प्राणी से भी (उत मर्त्यस्य द्विषः) "
            "हमारी रक्षा कीजिए (नः पाहि)।"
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
        "literal_meaning_hi": (
            "हे अग्निदेव! आइए (आ इहि); मैं आपके लिए (ते) इस प्रकार की भली स्तुतियों "
            "(इत्था इतराः गिरः — असुरों से भिन्न स्तुतियों) का भली-भाँति उच्चारण करता हूँ (सु ब्रवाणि); "
            "और आकर आप इन सोमरसों से (एभिः इन्दुभिः) वृद्धि को प्राप्त होइए (वर्धस्व)।"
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
        "literal_meaning_hi": (
            "हे अग्निदेव! वत्स ऋषि आपके मन को (ते मनः) उत्कृष्टतम सह-स्थान अर्थात् द्युलोक से भी "
            "(परमाच्चित् सधस्थात्) आपकी कामना करने वाली स्तुतिवाणी द्वारा (त्वां कामया गिरा) "
            "इस यज्ञ की ओर आकृष्ट करते हैं (आ यमत्)।"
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
        "literal_meaning_hi": (
            "हे अग्निदेव! अथर्वा ऋषि ने समस्त जगत् के धारक व यज्ञ के वाहक (विश्वस्य वाघतः) और "
            "मस्तक के समान सर्वोत्कृष्ट (मूर्ध्नः) कमलपत्र (पुष्करात् अधि) पर अरणिमन्थन द्वारा "
            "आपको उत्पन्न किया (निरमन्थत)।"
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
        "literal_meaning_hi": (
            "हे अग्निदेव! हमारे महान् रक्षण के लिए (महे ऊतये) स्वर्गादि लोकों में विशेष निवास का "
            "कारणभूत यह यज्ञकर्म (विवस्वत्) आप हमारे लिए सम्पादित कीजिए (आ भर); क्योंकि हमारे प्रत्यक्ष "
            "दर्शन के लिए (नः दृशे) आप ही द्योतमान देव हैं (देवः असि — इन्द्र आदि अप्रत्यक्ष हैं, "
            "पर आप गार्हपत्यादि रूप से प्रत्यक्ष दिखते हैं)।"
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
