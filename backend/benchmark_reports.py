"""Academic PDF reports for saved reference-benchmark measurements.

The report is descriptive: it never imputes missing measurements or treats
standardized deviations as quality, influence, or causation.
"""
from __future__ import annotations

import io
from xml.sax.saxutils import escape
from typing import Any

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether
from reportlab.graphics.shapes import Drawing, String
from reportlab.graphics.charts.barcharts import VerticalBarChart

from .reports import _font_setup, _shape, _fmt

LABELS = {
    'en': {
        'title': 'TNMAA Academic Reference Benchmark Report', 'coverage': 'Dataset coverage',
        'tracks': 'Track inventory and analysis coverage', 'statistics': 'Reference descriptive statistics',
        'deviation': 'Experimental-track deviations from reference means', 'metric': 'Metric', 'n': 'N',
        'mean': 'Mean', 'sd': 'Sample SD', 'range': 'Min – Max', 'year': 'Year', 'track': 'Track',
        'role': 'Role', 'analysis': 'Analysis ID', 'file': 'Source file', 'status': 'Measurement status',
        'linked': 'Linked', 'unlinked': 'Not linked', 'value': 'Value', 'difference': 'Difference',
        'z': 'Z-score', 'method': 'Methodological notes', 'generated': 'Generated (UTC)',
        'warning': 'Interpretation: all statistics are descriptive. A z-score is not a quality score and does not establish influence, copying, causation, or stylistic similarity.',
        'empty': 'No linked measurements are available. Link analyzed audio records to benchmark tracks to populate this report.',
        'chart': 'Standardized deviations (Z-scores; descriptive only)',
    },
    'fr': {
        'title': 'Rapport académique TNMAA – Benchmark de référence', 'coverage': 'Couverture du jeu de données',
        'tracks': 'Inventaire des titres et couverture des analyses', 'statistics': 'Statistiques descriptives des références',
        'deviation': 'Écarts du titre expérimental par rapport aux moyennes de référence', 'metric': 'Indicateur', 'n': 'N',
        'mean': 'Moyenne', 'sd': 'Écart-type', 'range': 'Min – Max', 'year': 'Année', 'track': 'Titre',
        'role': 'Rôle', 'analysis': 'ID analyse', 'file': 'Fichier source', 'status': 'État',
        'linked': 'Associé', 'unlinked': 'Non associé', 'value': 'Valeur', 'difference': 'Écart',
        'z': 'Score Z', 'method': 'Notes méthodologiques', 'generated': 'Généré (UTC)',
        'warning': 'Interprétation : les statistiques sont descriptives. Un score Z n’est pas une note de qualité et ne démontre ni influence, ni copie, ni causalité, ni similarité stylistique.',
        'empty': 'Aucune mesure associée. Associez les analyses audio enregistrées aux titres du benchmark.',
        'chart': 'Écarts standardisés (scores Z ; descriptifs uniquement)',
    },
    'ar': {
        'title': 'تقرير TNMAA الأكاديمي للمقارنة المرجعية', 'coverage': 'تغطية مجموعة البيانات',
        'tracks': 'قائمة الأغاني وتغطية التحليل', 'statistics': 'الإحصاءات الوصفية للأغاني المرجعية',
        'deviation': 'انحراف الأغنية التجريبية عن متوسط المراجع', 'metric': 'المؤشر', 'n': 'العدد',
        'mean': 'المتوسط', 'sd': 'الانحراف المعياري', 'range': 'الأدنى – الأعلى', 'year': 'السنة', 'track': 'الأغنية',
        'role': 'الدور', 'analysis': 'معرّف التحليل', 'file': 'الملف المصدر', 'status': 'حالة القياس',
        'linked': 'مرتبط', 'unlinked': 'غير مرتبط', 'value': 'القيمة', 'difference': 'الفرق',
        'z': 'درجة Z', 'method': 'ملاحظات منهجية', 'generated': 'تاريخ الإنشاء (UTC)',
        'warning': 'التفسير: جميع الإحصاءات وصفية. درجة Z ليست مقياساً للجودة ولا تثبت التأثير أو النسخ أو السببية أو التشابه الأسلوبي.',
        'empty': 'لا توجد قياسات مرتبطة حالياً. اربط التحاليل الصوتية المحفوظة بالأغاني لإعداد التقرير.',
        'chart': 'الانحرافات المعيارية (درجات Z؛ وصفية فقط)',
    },
}


def _p(value: Any, font: str, lang: str, style: ParagraphStyle) -> Paragraph:
    text = _shape(escape(str(value)), lang)
    return Paragraph(text, style)


def build_benchmark_pdf(report: dict[str, Any], lang: str = 'en') -> bytes:
    lang = lang if lang in LABELS else 'en'
    t = LABELS[lang]
    font = _font_setup(lang)
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=landscape(A4), rightMargin=13*mm, leftMargin=13*mm,
                            topMargin=12*mm, bottomMargin=12*mm,
                            title=t['title'], author='TunisiaNabil Music Audio Analyzer')
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name='BTitle', parent=styles['Title'], fontName=font, fontSize=17, leading=22,
                               alignment=TA_CENTER, textColor=colors.HexColor('#17324d'), spaceAfter=8))
    styles.add(ParagraphStyle(name='BHead', parent=styles['Heading2'], fontName=font, fontSize=11, leading=14,
                               textColor=colors.HexColor('#176b87'), spaceBefore=9, spaceAfter=5))
    styles.add(ParagraphStyle(name='BBody', parent=styles['BodyText'], fontName=font, fontSize=7.5, leading=10, spaceAfter=3))
    styles.add(ParagraphStyle(name='BSmall', parent=styles['BodyText'], fontName=font, fontSize=6.5, leading=8))
    story = [_p(t['title'], font, lang, styles['BTitle']),
             _p(report.get('benchmark_set', {}).get('name', 'Benchmark'), font, lang, styles['BBody']),
             _p(f"{t['generated']}: {report.get('generated_at', '')}", font, lang, styles['BSmall']), Spacer(1, 4)]

    coverage = [[t['coverage'], ''], [t['linked'], str(report.get('linked_track_count', 0))],
                [t['unlinked'], str(report.get('unlinked_track_count', 0))],
                [t['metric'], str(len(report.get('reference_summary', {})))]]
    table = Table(coverage, colWidths=[65*mm, 35*mm])
    table.setStyle(TableStyle([('SPAN',(0,0),(-1,0)),('BACKGROUND',(0,0),(-1,0),colors.HexColor('#17324d')),
                               ('TEXTCOLOR',(0,0),(-1,0),colors.white),('FONTNAME',(0,0),(-1,-1),font),
                               ('FONTSIZE',(0,0),(-1,-1),7),('GRID',(0,0),(-1,-1),.3,colors.HexColor('#ccd5df')),
                               ('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#f2f6f9')])]))
    story += [table, _p(t['tracks'], font, lang, styles['BHead'])]

    track_rows = [[t['year'], t['track'], t['role'], t['analysis'], t['file'], t['status']]]
    for tr in report.get('tracks', []):
        track_rows.append([str(tr.get('year','')), tr.get('title',''), tr.get('role',''),
                           str(tr.get('linked_analysis_id') or '—'), tr.get('linked_file_name') or '—',
                           t['linked'] if tr.get('analysis_available') else t['unlinked']])
    track_table = Table(track_rows, colWidths=[18*mm, 48*mm, 25*mm, 25*mm, 95*mm, 25*mm], repeatRows=1)
    track_table.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#17324d')),
                                     ('TEXTCOLOR',(0,0),(-1,0),colors.white),('FONTNAME',(0,0),(-1,-1),font),
                                     ('FONTSIZE',(0,0),(-1,-1),6.5),('GRID',(0,0),(-1,-1),.25,colors.HexColor('#ccd5df')),
                                     ('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#f2f6f9')]),
                                     ('VALIGN',(0,0),(-1,-1),'TOP')]))
    story.append(track_table)

    summaries = report.get('reference_summary', {})
    story.append(_p(t['statistics'], font, lang, styles['BHead']))
    stat_rows = [[t['metric'], t['n'], t['mean'], t['sd'], t['range']]]
    for metric, s in sorted(summaries.items()):
        sd = '—' if s.get('standard_deviation_sample') is None else _fmt(s['standard_deviation_sample'])
        stat_rows.append([metric, str(s.get('n',0)), _fmt(s.get('mean')), sd,
                          f"{_fmt(s.get('minimum'))} – {_fmt(s.get('maximum'))}"])
    if len(stat_rows) == 1:
        stat_rows.append([t['empty'], '', '', '', ''])
    stat_table = Table(stat_rows, colWidths=[92*mm, 18*mm, 35*mm, 35*mm, 45*mm], repeatRows=1)
    stat_table.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#176b87')),
                                    ('TEXTCOLOR',(0,0),(-1,0),colors.white),('FONTNAME',(0,0),(-1,-1),font),
                                    ('FONTSIZE',(0,0),(-1,-1),6.3),('GRID',(0,0),(-1,-1),.25,colors.HexColor('#ccd5df')),
                                    ('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#f2f6f9')]),
                                    ('VALIGN',(0,0),(-1,-1),'TOP')]))
    story.append(stat_table)

    deviations = []
    for tr in report.get('tracks', []):
        if tr.get('role') == 'experimental':
            for metric, d in (tr.get('experimental_deviations') or {}).items():
                deviations.append((tr.get('title',''), metric, d))
    story.append(_p(t['deviation'], font, lang, styles['BHead']))
    dev_rows = [[t['track'], t['metric'], t['value'], t['mean'], t['difference'], t['z']]]
    for title, metric, d in deviations:
        dev_rows.append([title, metric, _fmt(d.get('value')), _fmt(d.get('reference_mean')),
                         _fmt(d.get('difference_from_reference_mean')), _fmt(d.get('z_score'))])
    if len(dev_rows) == 1:
        dev_rows.append([t['empty'], '', '', '', '', ''])
    dev_table = Table(dev_rows, colWidths=[32*mm, 82*mm, 30*mm, 30*mm, 35*mm, 20*mm], repeatRows=1)
    dev_table.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#176b87')),
                                   ('TEXTCOLOR',(0,0),(-1,0),colors.white),('FONTNAME',(0,0),(-1,-1),font),
                                   ('FONTSIZE',(0,0),(-1,-1),6.2),('GRID',(0,0),(-1,-1),.25,colors.HexColor('#ccd5df')),
                                   ('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#f2f6f9')])]))
    story.append(dev_table)

    chart_data = [(metric, d.get('z_score')) for _, metric, d in deviations
                  if isinstance(d.get('z_score'), (int, float))]
    if chart_data:
        story.append(_p(t['chart'], font, lang, styles['BHead']))
        # A compact chart of Z scores only; the chart does not rank musical quality.
        shown = chart_data[:12]
        drawing = Drawing(245*mm, max(48*mm, 12*mm + len(shown)*7*mm))
        chart = VerticalBarChart()
        chart.x = 15*mm; chart.y = 12*mm; chart.height = max(35*mm, len(shown)*6*mm); chart.width = 215*mm
        chart.data = [[float(v) for _, v in shown]]
        chart.categoryAxis.categoryNames = [m[:18] for m, _ in shown]
        chart.categoryAxis.labels.angle = 35
        chart.categoryAxis.labels.fontName = font
        chart.categoryAxis.labels.fontSize = 5
        chart.valueAxis.labels.fontName = font
        chart.valueAxis.labels.fontSize = 6
        chart.valueAxis.valueMin = min(-1.0, min(float(v) for _,v in shown)-0.2)
        chart.valueAxis.valueMax = max(1.0, max(float(v) for _,v in shown)+0.2)
        chart.valueAxis.valueStep = max(0.5, round((chart.valueAxis.valueMax-chart.valueAxis.valueMin)/5, 1))
        chart.bars[0].fillColor = colors.HexColor('#3185a8')
        chart.barWidth = max(3, min(12, 160/len(shown)))
        drawing.add(chart)
        story.append(drawing)

    story.append(_p(t['method'], font, lang, styles['BHead']))
    for note in report.get('method_notes', []):
        story.append(_p('• ' + note, font, lang, styles['BBody']))
    story.append(_p(t['warning'], font, lang, styles['BSmall']))
    if not report.get('linked_track_count'):
        story.append(_p(t['empty'], font, lang, styles['BBody']))
    doc.build(story)
    return buf.getvalue()
