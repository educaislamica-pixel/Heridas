import io, datetime as dt
from xml.sax.saxutils import escape
from PIL import Image as PILImage
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image as RLImage, KeepTogether
from reportlab.graphics.shapes import Drawing, Line, PolyLine, String, Circle
from . import storage

BLUE, GREY, LINE = colors.HexColor("#0B5FA5"), colors.HexColor("#F3F5F7"), colors.HexColor("#D9DEE3")
DISCLAIMER = "La decisión clínica final corresponde al profesional sanitario."
SEX = {"female": "Mujer", "male": "Hombre", "other": "Otro", "unknown": "No indicado"}
WT = {"upp": "UPP", "uv": "UV", "uap": "UAP", "diabetic_foot": "Pie diabético", "surgical": "Quirúrgica", "traumatic": "Traumática", "other": "Otra"}
EXU = {"none": "Ninguno", "scant": "Escaso", "moderate": "Moderado", "abundant": "Abundante"}
ST = {"active": "Activa", "monitoring": "En seguimiento", "healed": "Cicatrizada", "referred": "Derivada", "closed": "Cerrada"}
DEC = {"accepted": "Aceptado", "edited": "Aceptado con cambios"}

def T(x) -> str:  # texto seguro para Paragraph y para la fuente estándar (WinAnsi)
    s = "-" if x is None or x == "" else str(x)
    return escape(s).replace("≥", ">=").replace("≤", "<=").encode("cp1252", "replace").decode("cp1252")
fd = lambda d: d.strftime("%d/%m/%Y")
num = lambda v: "-" if v is None else f"{float(v):g}"

def chart(title, pts, w=17 * cm, h=4.6 * cm, ymax=None):
    d = Drawing(w, h); L, B, R, Tp = 1.1 * cm, 0.8 * cm, 0.4 * cm, 0.7 * cm
    d.add(String(L, h - 0.45 * cm, T(title), fontSize=9, fontName="Helvetica-Bold"))
    if not pts: d.add(String(L, h / 2, "Sin datos", fontSize=9)); return d
    t0, t1 = min(p[0] for p in pts), max(p[0] for p in pts); top = ymax or max(1, max(p[1] for p in pts)) * 1.15
    X = lambda t: L + ((t - t0) / (t1 - t0) if t1 > t0 else .5) * (w - L - R); Y = lambda v: B + v / top * (h - B - Tp)
    for v in (0, top / 2, top):
        d.add(Line(L, Y(v), w - R, Y(v), strokeColor=LINE, strokeWidth=.5)); d.add(String(L - 3, Y(v) - 3, f"{v:.3g}", fontSize=7, textAnchor="end"))
    d.add(PolyLine([c for p in pts for c in (X(p[0]), Y(p[1]))], strokeColor=BLUE, strokeWidth=1.5))
    for p in pts: d.add(Circle(X(p[0]), Y(p[1]), 2, fillColor=BLUE, strokeColor=BLUE))
    stamp = lambda t: fd(dt.datetime.fromtimestamp(t))
    d.add(String(L, 2, stamp(t0), fontSize=7))
    if t1 > t0: d.add(String(w - R, 2, stamp(t1), fontSize=7, textAnchor="end"))
    return d

def fit(ph, bw, bh):
    r = min(bw / (ph.width_px or 1), bh / (ph.height_px or 1)); return (ph.width_px or 1) * r, (ph.height_px or 1) * r

def img(ph, bw, bh, variant="blob_web"):
    try: raw = storage.get(getattr(ph, variant))
    except Exception: return Paragraph("(imagen no disponible)", getSampleStyleSheet()["Normal"])
    w, h = fit(ph, bw, bh); return RLImage(io.BytesIO(raw), width=w, height=h)

def build(patient, wound, author, assessments, photos, analyses, period) -> bytes:
    ss = getSampleStyleSheet()
    H1 = ParagraphStyle("h1", parent=ss["Title"], fontSize=18, textColor=BLUE, alignment=0, spaceAfter=2)
    H2 = ParagraphStyle("h2", parent=ss["Heading2"], fontSize=12, textColor=BLUE, spaceBefore=10, spaceAfter=4, keepWithNext=1)
    N = ParagraphStyle("n", parent=ss["Normal"], fontSize=9, leading=12)
    S = ParagraphStyle("s", parent=N, fontSize=8, textColor=colors.HexColor("#6B7280"))
    tbl = lambda rows, widths, head=True: Table(rows, colWidths=widths, repeatRows=1 if head else 0, style=TableStyle(
        [("FONTSIZE", (0, 0), (-1, -1), 8), ("GRID", (0, 0), (-1, -1), .4, LINE), ("VALIGN", (0, 0), (-1, -1), "TOP")] +
        ([("BACKGROUND", (0, 0), (-1, 0), BLUE), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white)] if head else [("BACKGROUND", (0, 0), (0, -1), GREY)])))
    today = dt.date.today(); age = today.year - patient.birth_date.year - ((today.month, today.day) < (patient.birth_date.month, patient.birth_date.day))
    per = "Todo el historial" if not (period[0] or period[1]) else f"{fd(period[0]) if period[0] else 'inicio'} a {fd(period[1]) if period[1] else 'hoy'}"
    f = [Paragraph("Informe de seguimiento de herida", H1),
         Paragraph(f"Generado el {fd(today)} por {T(author)} · Periodo: {T(per)}", S), Spacer(1, 6), Paragraph("Datos del paciente", H2)]
    P = lambda x: Paragraph(T(x), N)
    f.append(tbl([[P("Paciente"), P(patient.full_name), P("Edad / sexo"), P(f"{age} años · {SEX.get(patient.sex, '-')}")],
                  [P("Diagnóstico principal"), P(patient.main_diagnosis), P("Fecha de alta"), P(fd(patient.admission_date))],
                  [P("Comorbilidades"), P(", ".join(patient.comorbidities) or "-"), P("Alergias"), P(", ".join(patient.allergies) or "-")],
                  [P("Antecedentes"), P(patient.relevant_history), "", ""]], [3.2 * cm, 6 * cm, 2.8 * cm, 5 * cm], head=False))
    f += [Paragraph("Herida", H2), tbl([[P("Tipo"), P(WT.get(wound.wound_type)), P("Localización"), P(wound.location + (f" ({wound.location_detail})" if wound.location_detail else ""))],
          [P("Clasificación"), P(wound.classification), P("Estado"), P(ST.get(wound.status))],
          [P("Inicio"), P(fd(wound.onset_date) if wound.onset_date else None), P("Valoraciones / fotos"), P(f"{len(assessments)} / {len(photos)}")]],
          [3.2 * cm, 6 * cm, 2.8 * cm, 5 * cm], head=False)]
    areas = [(a, float(a.length_cm) * float(a.width_cm)) for a in assessments if a.length_cm is not None and a.width_cm is not None]
    f.append(Paragraph("Evolución", H2))
    if len(areas) >= 2:
        a0, a1 = areas[0][1], areas[-1][1]
        f.append(Paragraph(f"Área (largo x ancho) registrada: {a0:g} cm<super>2</super> el {fd(areas[0][0].assessed_at)} y {a1:g} cm<super>2</super> el {fd(areas[-1][0].assessed_at)}" + (f" ({(a1 - a0) / a0 * 100:+.0f} %)." if a0 else "."), N))
    else: f.append(Paragraph("No hay suficientes mediciones para calcular la evolución del área.", N))
    f.append(Spacer(1, 4))
    ts = lambda a: a.assessed_at.timestamp()
    f.append(chart("Área (cm2)", [(ts(a), v) for a, v in areas]))
    f.append(chart("Dolor (0-10)", [(ts(a), a.pain_score) for a in assessments if a.pain_score is not None], ymax=10))
    f.append(Paragraph("Fotografías", H2))
    if not photos: f.append(Paragraph("No hay fotografías en el periodo.", N))
    elif len(photos) == 1: f += [img(photos[0], 9 * cm, 8 * cm), Paragraph(fd(photos[0].taken_at), S)]
    else:
        a, b = photos[0], photos[-1]
        f.append(Table([[img(a, 8.2 * cm, 7 * cm), img(b, 8.2 * cm, 7 * cm)], [Paragraph(f"Primera: {fd(a.taken_at)}", S), Paragraph(f"Última: {fd(b.taken_at)} (día {(b.taken_at - a.taken_at).days})", S)]], colWidths=[8.8 * cm, 8.8 * cm]))
        if len(photos) > 2:
            sel = photos[:12]; cells = [[Table([[img(p, 3.8 * cm, 3.8 * cm, "blob_thumb")], [Paragraph(fd(p.taken_at), S)]]) for p in sel[i:i + 4]] for i in range(0, len(sel), 4)]
            f += [Spacer(1, 6), Paragraph("Cronología", N), Table(cells)]
    f.append(Paragraph("Valoraciones", H2))
    rows = [["Fecha", "Tamaño LxAxP (cm)", "Área", "Exudado", "Tejidos % G/E/F/N", "Dolor", "Inf."]]
    for a in assessments:
        ar = float(a.length_cm) * float(a.width_cm) if a.length_cm is not None and a.width_cm is not None else None
        rows.append([fd(a.assessed_at), f"{num(a.length_cm)} x {num(a.width_cm)} x {num(a.depth_cm)}", "-" if ar is None else f"{ar:g}", EXU.get(a.exudate, "-"),
                     "/".join(num(v) for v in (a.tissue_granulation_pct, a.tissue_epithelial_pct, a.tissue_slough_pct, a.tissue_necrosis_pct)),
                     num(a.pain_score), "-" if a.infection_signs is None else ("Sí" if a.infection_signs else "No")])
    f.append(tbl(rows, [2.2 * cm, 3.8 * cm, 1.6 * cm, 2.3 * cm, 3.7 * cm, 1.4 * cm, 1.4 * cm]) if len(rows) > 1 else Paragraph("No hay valoraciones en el periodo.", N))
    f.append(Spacer(1, 4))
    notes = [(a, x) for a in assessments for x in [a.notes or ""] if x or a.dressing_used]
    for a, x in notes:
        f.append(Paragraph(f"<b>{fd(a.assessed_at)}</b>" + (f" · Apósito: {T(a.dressing_used)}" if a.dressing_used else "") + (f" · {T(x)}" if x else ""), N))
    f.append(Paragraph("Recomendaciones de cuidados", H2))
    if not analyses: f.append(Paragraph("No hay recomendaciones de apoyo por IA validadas por el profesional en este informe.", N))
    else:
        f.append(Paragraph("Generadas con apoyo de IA y revisadas por el profesional. Solo se incluyen los análisis aceptados.", S))
        for an in analyses:
            o = an.output; blk = [Paragraph(f"Análisis del {fd(an.created_at)} ({DEC[an.professional_decision]})", ParagraphStyle("b", parent=N, fontName="Helvetica-Bold", spaceBefore=6))]
            for title, items in (("Cuidados a valorar", o.get("care_recommendations", [])), ("Requiere valoración profesional", o.get("requires_professional_review", []))):
                if items: blk += [Paragraph(title, S)] + [Paragraph("• " + T(i), N) for i in items]
            if an.professional_notes: blk.append(Paragraph("Nota del profesional: " + T(an.professional_notes), N))
            f.append(KeepTogether(blk))
    f += [Spacer(1, 14), Paragraph(f"<b>{DISCLAIMER}</b>", N)]

    def page(c, d):
        c.saveState(); c.setStrokeColor(LINE); c.line(1.8 * cm, 1.5 * cm, A4[0] - 1.8 * cm, 1.5 * cm); c.setFont("Helvetica", 7); c.setFillColor(colors.HexColor("#6B7280"))
        c.drawString(1.8 * cm, 1.05 * cm, DISCLAIMER + " Documento de apoyo; no sustituye la historia clínica."); c.drawRightString(A4[0] - 1.8 * cm, 1.05 * cm, f"Página {d.page}"); c.restoreState()
    buf = io.BytesIO()
    SimpleDocTemplate(buf, pagesize=A4, leftMargin=1.8 * cm, rightMargin=1.8 * cm, topMargin=1.6 * cm, bottomMargin=2 * cm, title="Informe de seguimiento de herida", author=author).build(f, onFirstPage=page, onLaterPages=page)
    return buf.getvalue()
