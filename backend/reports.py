"""Academic PDF report generation for TNMAA v0.4.2.

Reports contain only values already stored in the analysis database. They do not
infer missing measurements or convert descriptive indicators into quality scores.
"""
from __future__ import annotations

import io
import json
from pathlib import Path
from typing import Any

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether


TRANSLATIONS = {
    "en": {
        "title": "TNMAA Academic Analysis Report", "project": "Research project", "analysis": "Audio analysis",
        "generated": "Report generated (UTC)", "description": "Project description", "dataset": "Dataset and analysis records",
        "sessions": "Research sessions", "metrics": "Measured audio features", "method": "Methodological notes and limitations",
        "file": "File", "id": "Analysis ID", "date": "Analyzed at (UTC)", "metric": "Metric", "value": "Stored value",
        "session": "Session", "purpose": "Purpose", "notes": "Research notes", "role": "Role", "year": "Year",
        "track": "Track", "artist": "Artist", "linked": "Linked analysis", "no_data": "No saved audio analyses are linked to this project.",
        "disclaimer": "Measurements are descriptive indicators. They are not ratings of artistic quality and do not establish causation or influence.",
        "limitations": "Interpret results in light of the measurement notes stored with each analysis. Estimates such as LRA, true peak, tempo, key and structural boundaries may require independent verification.",
    },
    "fr": {
        "title": "Rapport académique d’analyse TNMAA", "project": "Projet de recherche", "analysis": "Analyse audio",
        "generated": "Rapport généré (UTC)", "description": "Description du projet", "dataset": "Jeu de données et analyses",
        "sessions": "Sessions de recherche", "metrics": "Caractéristiques audio mesurées", "method": "Notes méthodologiques et limites",
        "file": "Fichier", "id": "ID analyse", "date": "Date d’analyse (UTC)", "metric": "Indicateur", "value": "Valeur enregistrée",
        "session": "Session", "purpose": "Objectif", "notes": "Notes de recherche", "role": "Rôle", "year": "Année",
        "track": "Titre", "artist": "Artiste", "linked": "Analyse associée", "no_data": "Aucune analyse audio enregistrée n’est associée à ce projet.",
        "disclaimer": "Les mesures sont des indicateurs descriptifs. Elles ne constituent pas une évaluation artistique et ne démontrent ni causalité ni influence.",
        "limitations": "Interprétez les résultats à la lumière des notes de mesure enregistrées pour chaque analyse. Les estimations de LRA, true peak, tempo, tonalité et frontières structurelles peuvent nécessiter une vérification indépendante.",
    },
    "ar": {
        "title": "تقرير TNMAA الأكاديمي للتحليل", "project": "المشروع البحثي", "analysis": "التحليل الصوتي",
        "generated": "تاريخ إنشاء التقرير (UTC)", "description": "وصف المشروع", "dataset": "مجموعة البيانات وسجلات التحليل",
        "sessions": "جلسات البحث", "metrics": "الخصائص الصوتية المقاسة", "method": "ملاحظات منهجية وحدود القياس",
        "file": "الملف", "id": "معرّف التحليل", "date": "تاريخ التحليل (UTC)", "metric": "المؤشر", "value": "القيمة المحفوظة",
        "session": "الجلسة", "purpose": "الهدف", "notes": "ملاحظات البحث", "role": "الدور", "year": "السنة",
        "track": "الأغنية", "artist": "الفنان", "linked": "التحليل المرتبط", "no_data": "لا توجد تحاليل صوتية محفوظة مرتبطة بهذا المشروع.",
        "disclaimer": "القياسات مؤشرات وصفية، وليست أحكاماً على الجودة الفنية ولا تثبت السببية أو التأثير.",
        "limitations": "يجب تفسير النتائج في ضوء ملاحظات القياس المحفوظة مع كل تحليل. وقد تتطلب تقديرات LRA وTrue Peak والسرعة والمفتاح والحدود البنيوية تحققاً مستقلاً.",
    },
}


def _font_setup(lang: str = "en"):
    """Register bundled Unicode fonts so reports render consistently on Windows/macOS/Linux."""
    asset_fonts = Path(__file__).resolve().parents[1] / "assets" / "fonts"
    preferred = "TNMAAArabic" if lang == "ar" else "TNMAAUnicode"
    candidates = [
        ("TNMAAArabic", asset_fonts / "NotoSansArabic-Regular.ttf"),
        ("TNMAAUnicode", asset_fonts / "NotoSans-Regular.ttf"),
    ]
    for name, path in candidates:
        if name == preferred and path.exists():
            try:
                if name not in pdfmetrics.getRegisteredFontNames():
                    pdfmetrics.registerFont(TTFont(name, str(path)))
                return name
            except Exception:
                pass
    return "Helvetica"


def _shape(text: str, lang: str) -> str:
    if lang != "ar":
        return text
    try:
        import arabic_reshaper
        from bidi.algorithm import get_display
        return get_display(arabic_reshaper.reshape(text))
    except Exception:
        return text


def _fmt(value: Any) -> str:
    if value is None:
        return "—"
    if isinstance(value, float):
        return f"{value:.4f}".rstrip("0").rstrip(".")
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False, sort_keys=True)
    return str(value)


def _flatten_metrics(result: dict[str, Any]) -> list[tuple[str, Any]]:
    rows: list[tuple[str, Any]] = []
    excluded = {"file_name", "analysis_id", "measurement_notes", "advanced_error", "user_section_annotations"}
    for key, value in result.items():
        if key in excluded or value is None:
            continue
        if isinstance(value, (str, int, float, bool)):
            rows.append((key.replace("_", " "), value))
    bands = result.get("frequency_bands")
    if isinstance(bands, dict):
        for band, values in bands.items():
            if isinstance(values, dict):
                for metric, value in values.items():
                    rows.append((f"Frequency band / {band} / {metric}", value))
    advanced = result.get("advanced")
    if isinstance(advanced, dict):
        def walk(prefix: str, node: Any):
            if isinstance(node, dict):
                for k, v in node.items():
                    walk(f"{prefix}.{k}" if prefix else k, v)
            elif isinstance(node, list):
                rows.append((prefix.replace("_", " "), _fmt(node)))
            elif node is not None and isinstance(node, (str, int, float, bool)):
                rows.append((f"Advanced / {prefix.replace('_', ' ')}", node))
        walk("", advanced)
    return rows


def build_analysis_pdf(analysis: dict[str, Any], lang: str = "en") -> bytes:
    lang = lang if lang in TRANSLATIONS else "en"
    t = TRANSLATIONS[lang]
    font = _font_setup(lang)
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=17*mm, leftMargin=17*mm, topMargin=17*mm, bottomMargin=17*mm, title=t["title"])
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="TNTitle", parent=styles["Title"], fontName=font, fontSize=18, leading=23, textColor=colors.HexColor("#17324d"), alignment=TA_CENTER, spaceAfter=8))
    styles.add(ParagraphStyle(name="TNHead", parent=styles["Heading2"], fontName=font, fontSize=12, leading=16, textColor=colors.HexColor("#176b87"), spaceBefore=10, spaceAfter=6))
    styles.add(ParagraphStyle(name="TNBody", parent=styles["BodyText"], fontName=font, fontSize=8.5, leading=12, spaceAfter=4))
    styles.add(ParagraphStyle(name="TNSmall", parent=styles["BodyText"], fontName=font, fontSize=7, leading=9))
    story = [Paragraph(_shape(t["title"], lang), styles["TNTitle"]), Paragraph(_shape(f'{t["file"]}: {_fmt(analysis.get("file_name"))}', lang), styles["TNBody"]), Paragraph(_shape(f'{t["id"]}: {_fmt(analysis.get("analysis_id"))} · {t["generated"]}: {_fmt(analysis.get("created_at"))}', lang), styles["TNSmall"]), Spacer(1, 8)]
    story.append(Paragraph(_shape(t["metrics"], lang), styles["TNHead"]))
    rows = [[_shape(t["metric"], lang), _shape(t["value"], lang)]] + [[_shape(k, lang), _shape(_fmt(v), lang)] for k, v in _flatten_metrics(analysis)]
    table = Table(rows, colWidths=[90*mm, 85*mm], repeatRows=1)
    table.setStyle(TableStyle([("BACKGROUND", (0,0),(-1,0),colors.HexColor("#17324d")),("TEXTCOLOR",(0,0),(-1,0),colors.white),("FONTNAME",(0,0),(-1,-1),font),("FONTSIZE",(0,0),(-1,-1),7),("GRID",(0,0),(-1,-1),0.25,colors.HexColor("#ccd5df")),("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,colors.HexColor("#f2f6f9")]),("VALIGN",(0,0),(-1,-1),"TOP"),("LEFTPADDING",(0,0),(-1,-1),5),("RIGHTPADDING",(0,0),(-1,-1),5)]))
    story.append(table)
    story.append(Paragraph(_shape(t["method"], lang), styles["TNHead"]))
    notes = analysis.get("measurement_notes")
    if isinstance(notes, list):
        for note in notes:
            story.append(Paragraph("• " + _shape(str(note), lang), styles["TNBody"]))
    elif notes:
        story.append(Paragraph(_shape(_fmt(notes), lang), styles["TNBody"]))
    story += [Paragraph(_shape(t["limitations"], lang), styles["TNBody"]), Paragraph(_shape(t["disclaimer"], lang), styles["TNSmall"])]
    doc.build(story)
    return buffer.getvalue()


def build_project_pdf(project: dict[str, Any], analyses: list[dict[str, Any]], sessions: list[dict[str, Any]], benchmarks: list[dict[str, Any]], lang: str = "en") -> bytes:
    lang = lang if lang in TRANSLATIONS else "en"
    t = TRANSLATIONS[lang]
    font = _font_setup(lang)
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=15*mm, leftMargin=15*mm, topMargin=16*mm, bottomMargin=16*mm, title=t["title"])
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="TNTitle", parent=styles["Title"], fontName=font, fontSize=18, leading=23, textColor=colors.HexColor("#17324d"), alignment=TA_CENTER, spaceAfter=8))
    styles.add(ParagraphStyle(name="TNHead", parent=styles["Heading2"], fontName=font, fontSize=12, leading=16, textColor=colors.HexColor("#176b87"), spaceBefore=10, spaceAfter=6))
    styles.add(ParagraphStyle(name="TNBody", parent=styles["BodyText"], fontName=font, fontSize=8.5, leading=12, spaceAfter=4))
    story = [Paragraph(_shape(t["title"], lang), styles["TNTitle"]), Paragraph(_shape(f'{t["project"]}: {project["name"]}', lang), styles["TNBody"]), Paragraph(_shape(f'{t["generated"]}: {project.get("report_generated_at", "")}', lang), styles["TNBody"])]
    if project.get("description"):
        story.append(Paragraph(_shape(f'{t["description"]}: {project["description"]}', lang), styles["TNBody"]))
    story.append(Paragraph(_shape(t["dataset"], lang), styles["TNHead"]))
    if analyses:
        data = [[t["id"], t["file"], t["date"], "LUFS", "RMS", "Tempo"]]
        for a in analyses:
            r = a["result"]
            adv = r.get("advanced", {}) if isinstance(r.get("advanced"), dict) else {}
            rhythm = adv.get("rhythm", {}) if isinstance(adv.get("rhythm"), dict) else {}
            data.append([str(a["id"]), a["file_name"], a["created_at"], _fmt(r.get("integrated_lufs_ebu_r128")), _fmt(r.get("rms_dbfs")), _fmt(rhythm.get("estimated_bpm", r.get("estimated_tempo_bpm")))])
        tbl = Table(data, colWidths=[15*mm, 55*mm, 42*mm, 20*mm, 20*mm, 20*mm], repeatRows=1)
        tbl.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#17324d")),("TEXTCOLOR",(0,0),(-1,0),colors.white),("FONTNAME",(0,0),(-1,-1),font),("FONTSIZE",(0,0),(-1,-1),6.5),("GRID",(0,0),(-1,-1),0.25,colors.HexColor("#ccd5df")),("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,colors.HexColor("#f2f6f9")]),("VALIGN",(0,0),(-1,-1),"TOP")]))
        story.append(tbl)
        notes_added = False
        for item in analyses:
            notes = item["result"].get("measurement_notes")
            if notes:
                if not notes_added:
                    story.append(Paragraph(_shape(t["method"] + " — Notes by analysis", lang), styles["TNHead"]))
                    notes_added = True
                story.append(Paragraph(_shape(item["file_name"], lang), styles["TNBody"]))
                if isinstance(notes, list):
                    for note in notes:
                        story.append(Paragraph("• " + _shape(str(note), lang), styles["TNBody"]))
                else:
                    story.append(Paragraph(_shape(_fmt(notes), lang), styles["TNBody"]))
    else:
        story.append(Paragraph(_shape(t["no_data"], lang), styles["TNBody"]))
    if benchmarks:
        story.append(Paragraph(_shape(t["dataset"] + " — Benchmark tracks", lang), styles["TNHead"]))
        data = [[t["year"], t["track"], t["artist"], t["role"], t["linked"]]]
        data += [[str(x["year"]), x["title"], x.get("artist", ""), x["role"], str(x.get("linked_analysis_id") or "—")] for x in benchmarks]
        tbl = Table(data, colWidths=[17*mm, 55*mm, 43*mm, 28*mm, 28*mm], repeatRows=1)
        tbl.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#176b87")),("TEXTCOLOR",(0,0),(-1,0),colors.white),("FONTNAME",(0,0),(-1,-1),font),("FONTSIZE",(0,0),(-1,-1),7),("GRID",(0,0),(-1,-1),0.25,colors.HexColor("#ccd5df")),("VALIGN",(0,0),(-1,-1),"TOP")]))
        story.append(tbl)
    if sessions:
        story.append(Paragraph(_shape(t["sessions"], lang), styles["TNHead"]))
        for s in sessions:
            story.append(KeepTogether([Paragraph(_shape(f'{t["session"]}: {s["title"]} · {s["created_at"]}', lang), styles["TNBody"]), Paragraph(_shape(f'{t["purpose"]}: {s.get("purpose", "")}', lang), styles["TNBody"]), Paragraph(_shape(f'{t["notes"]}: {s.get("notes", "")}', lang), styles["TNBody"])]))
    story.append(Paragraph(_shape(t["method"], lang), styles["TNHead"]))
    story.append(Paragraph(_shape(t["limitations"], lang), styles["TNBody"]))
    story.append(Paragraph(_shape(t["disclaimer"], lang), styles["TNBody"]))
    doc.build(story)
    return buffer.getvalue()
