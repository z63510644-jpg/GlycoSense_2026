"""GlycoSense — Flask edition.

Server-rendered frontend for the same GlycoSense assessment. It reuses the exact
stylesheet of the React build and calls the same FastAPI service, so the look and
the numbers are identical. Only the interface technology changes: Jinja templates
instead of React components.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from decimal import Decimal, ROUND_HALF_UP

from flask import Flask, redirect, render_template, request, session, url_for

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
API = os.environ.get("API_BASE_URL", "https://glycosense2-api.vercel.app").rstrip("/")

with open(os.path.join(BASE_DIR, "data.json"), encoding="utf-8") as fh:
    _DATA = json.load(fh)

TXT = _DATA["TXT"]
DEMOS = _DATA["DEMOS"]
ICONS = _DATA["ICONS"]

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "glycosense-flask-edition")

# Same field definitions and HTML constraints as the React form.
FIELDS = [
    ("age", "age", "years", "18", "110", "1"),
    ("hba1c", "hba1c", "%", "3", "20", "0.1"),
    ("fasting_glucose", "fasting", "mg/dL", "20", "700", "0.1"),
    ("ogtt_2h", "ogtt", "mg/dL", "20", "700", "0.1"),
    ("bmi", "bmi", "kg/m²", "10", "80", "0.1"),
    ("systolic_bp", "bp", "mmHg", "60", "260", "1"),
]

QUESTIONS = [
    ("family_history", "family", "contextualInfo", "Users@18"),
    ("smoking", "smoking", "chooseAnswer", "Cigarette@18"),
    ("physical_activity", "activity", "chooseAnswer", "Activity@18"),
]

NUMERIC = [f[0] for f in FIELDS]

ADVICE = {
    "low": [("g1", "e1"), ("g2", "e2"), ("g3", "e3")],
    "mid": [("m1", "f1"), ("m2", "f2"), ("m3", "f3")],
    "high": [("h1", "j1"), ("h2", "j2"), ("h3", "j3")],
    "very": [("v1", "k1"), ("v2", "k2"), ("v3", "k3")],
}

CLINICAL_LABELS = {
    "hba1c": ("HbA1c", "السكر التراكمي"),
    "fasting_glucose": ("Fasting glucose", "سكر صائم"),
    "ogtt_2h": ("2-hour OGTT", "اختبار تحمل الجلوكوز"),
}

CLINICAL_STATUS = {
    "diabetes_range": ("Diabetes range — confirm", "ضمن نطاق السكري ويحتاج تأكيدًا"),
    "prediabetes_range": ("Prediabetes range", "ضمن نطاق ما قبل السكري"),
    "below_threshold": ("Below prediabetes threshold", "أقل من حدود ما قبل السكري"),
}

AR_REFERENCE = {
    "hba1c": {
        "below": "أقل من 5.7%",
        "pre": "من 5.7% إلى أقل من 6.5%",
        "high": "6.5% أو أكثر",
    },
    "fasting_glucose": {
        "below": "أقل من 100 mg/dL",
        "pre": "من 100 إلى أقل من 126 mg/dL",
        "high": "126 mg/dL أو أكثر",
    },
    "ogtt_2h": {
        "below": "أقل من 140 mg/dL",
        "pre": "من 140 إلى أقل من 200 mg/dL",
        "high": "200 mg/dL أو أكثر",
    },
}

GUIDELINE = (
    "مرجع المعايير الطبية: جمعية السكري الأمريكية 2026",
    "Guideline source: ADA Standards of Care 2026",
)


def js_number(value):
    """Match JavaScript's Number(): whole values become ints in the JSON body."""
    number = float(value)
    return int(number) if number.is_integer() else number


def js_tofixed(value, digits=1):
    """Match JavaScript's Number.prototype.toFixed.

    Decimal(float) keeps the exact binary value, so a value stored just below a
    half rounds down exactly as JavaScript does.
    """
    quantum = Decimal(1).scaleb(-digits)
    return format(Decimal(float(value)).quantize(quantum, rounding=ROUND_HALF_UP), "f")


def post_json(path, payload):
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(API + path, data=data, method="POST")
    req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))


def read_form(source):
    values = {name: (source.get(name) or "").strip() for name in NUMERIC}
    for name, _, _, _ in QUESTIONS:
        raw = (source.get(name) or "").strip()
        values[name] = raw if raw in ("yes", "no") else ""
    return values


def is_complete(values):
    return all(values[name] for name in NUMERIC) and all(
        values[name] for name, _, _, _ in QUESTIONS
    )


def language():
    lang = request.args.get("lang") or session.get("lang") or "en"
    return "ar" if lang == "ar" else "en"


def base_context(lang, values, page):
    t = TXT[lang]
    rtl = lang == "ar"
    return {
        "t": t,
        "icons": ICONS,
        "demos": DEMOS,
        "rtl": rtl,
        "lang": lang,
        "values": values,
        "page": page,
        "context_label": (
            ("ملخص التقييم" if rtl else "Assessment overview")
            if page == "results"
            else ("مساحة التقييم" if rtl else "Assessment workspace")
        ),
    }


def render_input(lang, values, error=""):
    ctx = base_context(lang, values, "input")
    ctx.update(
        {
            "fields": FIELDS,
            "questions": QUESTIONS,
            "error": error,
            "complete": is_complete(values),
        }
    )
    return render_template("input.html", **ctx)


@app.get("/")
def index():
    lang = language()
    session["lang"] = lang
    values = session.get("values") or {name: "" for name in NUMERIC}
    for name, _, _, _ in QUESTIONS:
        values.setdefault(name, "")
    return render_input(lang, values)


def run_analysis(values):
    """Call the same three endpoints the React client calls, with the same payloads."""
    assess_payload = {
        "age": js_number(values["age"]),
        "glucose_2h": js_number(values["ogtt_2h"]) if values["ogtt_2h"] else None,
        "bmi": js_number(values["bmi"]),
        "systolic_bp": js_number(values["systolic_bp"]),
        "family_history": values["family_history"] == "yes",
        "smoking": values["smoking"] == "yes",
        "physical_activity": values["physical_activity"],
    }
    clinical_payload = {
        "age": js_number(values["age"]),
        "hba1c": js_number(values["hba1c"]) if values["hba1c"] else None,
        "fasting_glucose": (
            js_number(values["fasting_glucose"]) if values["fasting_glucose"] else None
        ),
        "ogtt_2h": js_number(values["ogtt_2h"]) if values["ogtt_2h"] else None,
    }

    result = post_json("/api/assess", assess_payload)
    clinical = post_json("/api/clinical/interpret", clinical_payload)

    ml = None
    ogtt = values["ogtt_2h"]
    age = values["age"]
    if ogtt and 40 <= float(ogtt) <= 300 and 21 <= float(age) <= 81:
        try:
            ml = post_json(
                "/api/ml/predict",
                {
                    "age": js_number(age),
                    "glucose": js_number(ogtt),
                    "bmi": js_number(values["bmi"]),
                },
            )
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, ValueError):
            ml = None
    return result, clinical, ml


@app.post("/analyze")
def analyze():
    lang = language()
    session["lang"] = lang
    values = read_form(request.form)
    session["values"] = values

    if not is_complete(values):
        return render_input(lang, values, TXT[lang]["apiError"])

    try:
        result, clinical, ml = run_analysis(values)
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, ValueError):
        return render_input(lang, values, TXT[lang]["apiError"])

    return render_results(lang, values, result, clinical, ml)


@app.route("/lang", methods=["GET", "POST"])
def switch_language():
    source = request.args if request.method == "GET" else request.form
    lang = "ar" if (source.get("next_lang") == "ar") else "en"
    session["lang"] = lang
    values = read_form(source)
    if any(values.values()):
        session["values"] = values

    if source.get("page") == "results" and is_complete(values):
        try:
            result, clinical, ml = run_analysis(values)
            return render_results(lang, values, result, clinical, ml)
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, ValueError):
            pass
    return redirect(url_for("index", lang=lang))


@app.post("/edit")
def edit():
    lang = language()
    session["lang"] = lang
    values = read_form(request.form)
    session["values"] = values
    return redirect(url_for("index", lang=lang))


def render_results(lang, values, result, clinical, ml):
    t = TXT[lang]
    rtl = lang == "ar"
    ctx = base_context(lang, values, "results")

    score = result["score"]
    band = (
        "very"
        if score >= 75
        else "high"
        if score >= 50
        else "mid"
        if score >= 25
        else "low"
    )
    band_name = {"low": t["lower"], "mid": t["middle"], "high": t["higher"], "very": t["veryHigh"]}[band]
    title = {"low": t["lowTitle"], "mid": t["midTitle"], "high": t["highTitle"], "very": t["veryTitle"]}[band]
    intro = {"low": t["lowIntro"], "mid": t["midIntro"], "high": t["highIntro"], "very": t["veryIntro"]}[band]

    factors = [t.get(key + "Factor", key) for key in result.get("factors", [])]
    prefix = "مثال: " if rtl else "Example: "
    guidance = [
        {"n": i + 1, "title": t[a], "example": t[b].replace(prefix, "")}
        for i, (a, b) in enumerate(ADVICE[band])
    ]

    tests = []
    for test in clinical.get("tests", []):
        key = test["key"]
        labels = CLINICAL_LABELS.get(key, (key, key))
        status = CLINICAL_STATUS.get(test.get("category"), ("", ""))
        reference = test.get("reference", "")
        if rtl:
            row = AR_REFERENCE.get(key)
            if row:
                reference = (
                    row["below"]
                    if test.get("category") == "below_threshold"
                    else row["pre"]
                    if test.get("category") == "prediabetes_range"
                    else row["high"]
                )
        value = test["value"]
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            value = js_number(value)
        tests.append(
            {
                "label": labels[1] if rtl else labels[0],
                "value": value,
                "unit": test["unit"],
                "category": test.get("category", ""),
                "status": status[1] if rtl else status[0],
                "reference": reference,
            }
        )

    metrics = []
    if ml:
        metrics = [
            (t["modelScoreLabel"], js_tofixed(ml["model_score"])),
            (t["holdoutAccuracy"], js_tofixed(ml["metrics"]["accuracy"] * 100)),
            (t["rocAuc"], js_tofixed(ml["metrics"]["roc_auc"] * 100)),
            (t["precisionLabel"], js_tofixed(ml["metrics"]["precision"] * 100)),
            (t["recallLabel"], js_tofixed(ml["metrics"]["recall"] * 100)),
            (t["f1Label"], js_tofixed(ml["metrics"]["f1"] * 100)),
        ]

    profile = [
        (t["age"], f"{values['age']} {t['years']}"),
        (t["bmi"], f"{values['bmi']} kg/m²"),
        (t["bp"], f"{values['systolic_bp']} mmHg"),
        (t["family"], t["yes"] if values["family_history"] == "yes" else t["no"]),
        (t["smoking"], t["yes"] if values["smoking"] == "yes" else t["no"]),
        (t["activity"], t["yes"] if values["physical_activity"] == "yes" else t["no"]),
    ]

    ctx.update(
        {
            "score": js_number(score) if isinstance(score, (int, float)) else score,
            "score_pct": min(score, 100),
            "band": band,
            "band_name": band_name,
            "title": title,
            "intro": intro,
            "factors": factors,
            "guidance": guidance,
            "tests": tests,
            "clinical_note": clinical["notes"]["ar" if rtl else "en"],
            "guideline_url": clinical.get("guideline_url", ""),
            "guideline_label": GUIDELINE[0] if rtl else GUIDELINE[1],
            "ml": ml,
            "metrics": metrics,
            "model_name": ("الانحدار اللوجستي" if rtl else ml["model_name"]) if ml else "",
            "ml_note": (ml["notes"]["ar" if rtl else "en"]) if ml else "",
            "profile": profile,
        }
    )
    return render_template("results.html", **ctx)


@app.get("/healthz")
def healthz():
    return {"status": "ok", "service": "glycosense-flask"}


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
