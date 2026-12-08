from nirnay.extract import extract_gr
from nirnay.ocr import merge_second_reading
from nirnay.reading import ReadLine, ReadPage, _digit_stream
from nirnay.textlayer import Verdict, assess

# OCR lines modelled on Finance GR 202610011147080405, page 1 (real document).
OCR = [
    "नियोजन विभागाकडून वर्ग करण्यात",
    "आलेल्या पदांचे वित्त विभाग (खुद्द) च्या",
    "आस्थापनेवर समावेशन करण्याबाबत.",
    "महाराष्ट्र शासन",
    "वित्त विभाग,",
    "शासन निर्णय क्र. विविआ- २०२६ /प्र.क्र.२६२(ई-१८६८१३०)/प्रशासन-१",
    "मंत्रालय, मुंबई - ४०० ०३२.",
    "दिनांक : ०१.१०. २०२६",
    "संदर्भ- १) नियोजन विभाग, शासन निर्णय क्र.निविआ ४०२६/प्र.क्र.३१८/कार्या.१४२१,",
    "दिनांक २५.०८.२०२६",
    "प्रस्तावना",
    "यासाठी रु. 150.00 लक्ष इतका निधी मंजूर करण्यात येत आहे.",
    "तसेच रुपये ३,२०,५०० खर्चास मान्यता.",
]
# The corrupted text layer of the same page: words broken, digits intact.
LAYER = (
    "शासि निर्गय क्र. निनिआ- 2026 /प्र.क्र.262(ई-1868130)/प्रशासि-1 नदिाांक : 01.10. 2026 "
    "रु. 150.00 लक्ष"
)


def page(lines: list[str], conf: float = 0.95, layer: str = LAYER) -> ReadPage:
    p = ReadPage(1, 595, 842, "corrupt", layer_digits=_digit_stream(layer))
    p.lines = [
        ReadLine(t, (10, 20 * i, 300, 20 * i + 15), conf, "ocr") for i, t in enumerate(lines)
    ]
    return p


def by_name(fields, name):
    return [f for f in fields if f.name == name]


def test_core_fields():
    fs = extract_gr([page(OCR)], "202610011147080405")
    (subj,) = by_name(fs, "subject")
    assert subj.value.startswith("नियोजन विभागाकडून") and subj.value.endswith("करण्याबाबत.")
    assert by_name(fs, "department")[0].value == "वित्त विभाग"
    assert by_name(fs, "doc_kind")[0].value == "निर्णय"
    gr = by_name(fs, "gr_number")[0]
    assert gr.value.startswith("विविआ")
    assert gr.status == "verified"  # 2026, 262, 1868130 all present in the text layer
    d = by_name(fs, "date")[0]
    assert d.value == "2026-10-01" and d.status == "verified"
    refs = by_name(fs, "reference")
    assert [r.value for r in refs] == ["2026-08-25"]


def test_amounts_cross_checked_against_text_layer():
    fs = extract_gr([page(OCR)], "202610011147080405")
    amts = {f.value: f for f in by_name(fs, "amount")}
    assert amts["15000000"].status == "verified"  # लक्ष = lakh; 150 present in layer
    assert amts["320500"].status == "auto"  # OCR-only, confident, no second source
    assert amts["320500"].checks == []


def test_low_confidence_goes_to_review():
    fs = extract_gr([page(OCR, conf=0.6, layer="")], None)
    assert {f.status for f in fs} == {"review"}


def test_date_far_from_gr_id_is_not_verified():
    fs = extract_gr([page(OCR)], "202401011147080405")
    assert by_name(fs, "date")[0].status == "auto"


def test_digit_runs_do_not_match_inside_longer_numbers():
    p = page([], layer="रु. 2150")
    assert p.has_digits("2150") and not p.has_digits("150")


def test_corrupt_text_layer_detected():
    real_layer = (
        "नियोजि निभागाकडूि िगग करण्यात आलेल्या पदाांचे नित्त निभाग महाराष्ट्र शासि नित्त निभाग, "
        "शासि निर्गय क्र. निनिआ- 2026 नदिाांक : 01.10. 2026 सांदभग - 1) नियोजि निभाग"
    )
    assert assess(real_layer).verdict is Verdict.CORRUPT
    clean = "महाराष्ट्र शासन वित्त विभाग शासन निर्णय क्रमांक दिनांक मंत्रालय मुंबई " * 3
    assert assess(clean).verdict is Verdict.OK
    assert assess("   12 ").verdict is Verdict.EMPTY


def test_marathi_month_dates_and_subject_date_skipped():
    lines = [
        "भत्त्याच्या दरात दिनांक १ जानेवारी, २०२४",  # subject: must not become the issue date
        "महाराष्ट्र शासन",
        "वित्त विभाग",
        "शासन निर्णय क्रमांकः मभवा-१३२४ /प्र. क्र.०३ /सेवा-९",
        "दिनांक : १० जुले, २०२४",  # OCR variant of जुलै
        "वाचा- भारत सरकार, वित्त मंत्रालय क्रमांक : १/३(२), दिनांक ०३जून, २०२४",
    ]
    fs = extract_gr([page(lines, layer="1324 03 9 2024")], "202407101109313705")
    assert by_name(fs, "date")[0].value == "2024-07-10"
    assert by_name(fs, "date")[0].status == "verified"
    assert by_name(fs, "gr_number")[0].value.startswith("मभवा")
    assert by_name(fs, "reference")[0].value == "2024-06-03"


def test_amount_unit_on_next_line_and_case_ending():
    lines = ["महाराष्ट्र शासन", "प्रकल्पाकरीता बँकेकडून प्राप्त रु.102.1581", "कोटी निधी",
             "प्राधिकरणाला रु.3000 कोटीची शासन हमी"]
    fs = extract_gr([page(lines, layer="102.1581 3000")], None)
    amts = by_name(fs, "amount")
    assert [a.value for a in amts] == ["1021581000", "30000000000"]
    assert "joined across a line break" in amts[0].checks
    assert amts[0].bbox == (10, 20, 300, 55)  # union of both lines


def test_reference_date_wrapped_to_next_line():
    lines = ["महाराष्ट्र शासन", "नगर विकास विभाग", "शासन निर्णय क्रमांक- एमआरडी-३३२६/प्र.क्र.७७",
             "दिनांक : २९ सप्टेंबर, २०२६", "वाचा :",
             "१. नगर विकास विभाग, शासन निर्णय क्र.एमआरडी-३३१६, दिनांक २१ डिसेंबर,", "२०१७.",
             "प्रस्तावना :-"]
    fs = extract_gr([page(lines, layer="")], "202609291823356625")
    (ref,) = by_name(fs, "reference")
    assert ref.value == "2017-12-21" and "joined across a line break" in ref.checks


def test_table_cells_take_unit_from_heading_and_always_need_review():
    rows = [
        "(रु. लाखात)",
        "योजनेचे नाव लेखाशिर्ष सन २०२५-२६ दिनांक ०१.१०.२०२६",
        "आश्रमशाळा | २२२५डी७३४ | ५०, इतर खर्च ३५००.०० २.००",
        "उपरोक्तप्रमाणे निधी वितरीत करण्यात येत आहे.",
        "टक्केवारी १२.५०",
    ]
    amounts = by_name(extract_gr([page(rows)]), "amount")
    assert [a.value for a in amounts] == ["350000000", "200000"]
    assert {a.status for a in amounts} == {"review"}


def test_prose_word_lakshat_is_not_a_table_heading():
    rows = ["सूचना लक्षात घेऊन पुढील कार्यवाही करावी.", "आवृत्ती १२.५०"]
    assert by_name(extract_gr([page(rows)]), "amount") == []


def test_subject_with_stray_latin_goes_to_review():
    lines = ["प्रकल्पाकरीता eshiya बँकेकडून", "महाराष्ट्र शासन", "नगर विकास विभाग"]
    (subj,) = by_name(extract_gr([page(lines)]), "subject")
    assert subj.status == "review" and subj.checks


def test_second_reading_replaces_only_clean_marathi_words():
    assert merge_second_reading("गट-क atte कर्मचारी", "गट-क मधील कर्मचारी") == "गट-क मधील कर्मचारी"
    assert merge_second_reading("प्रकल्प eshiya", "प्रकल्प 651/8") == "प्रकल्प eshiya"
    assert merge_second_reading("एक abc", "एक दोन तीन") == "एक abc"
