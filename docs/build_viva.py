"""Generate Word and PDF study guides from the maintained viva-question Markdown file."""
from pathlib import Path
import re
from docx import Document
from docx.shared import Inches,Pt,RGBColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,PageBreak
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from xml.sax.saxutils import escape
ROOT=Path(__file__).resolve().parents[1]; src=ROOT/"docs/VIVA_QA.md"; text=src.read_text()
# Convert the Markdown headings and answers into an editable Word document.
doc=Document(); sec=doc.sections[0]; sec.top_margin=Inches(.7);sec.bottom_margin=Inches(.7)
doc.add_heading("Viva Voce Questions and Answers",0)
for line in text.splitlines()[1:]:
    if not line.strip(): continue
    if line.startswith("## "): doc.add_heading(line[3:],level=1)
    elif line.startswith("**") and line.endswith("**"): doc.add_heading(line.strip("*"),level=3)
    else: doc.add_paragraph(line)
doc.save(ROOT/"docs/VIVA_QA.docx")
styles=getSampleStyleSheet()
styles.add(ParagraphStyle(name="Q",parent=styles["Heading3"],fontName="Helvetica-Bold",fontSize=9.5,leading=12,textColor="#164f78",spaceBefore=6,spaceAfter=2))
styles.add(ParagraphStyle(name="A",parent=styles["BodyText"],fontName="Helvetica",fontSize=8.5,leading=11,spaceAfter=5))
story=[Paragraph("Viva Voce Questions and Answers",styles["Title"])]
# Mirror the same source content in a compact PDF for easy sharing and printing.
for line in text.splitlines()[1:]:
    if not line.strip(): continue
    if line.startswith("## "): story.append(Paragraph(escape(line[3:]),styles["Heading2"]))
    elif line.startswith("**") and line.endswith("**"): story.append(Paragraph(escape(line.strip("*")),styles["Q"]))
    else: story.append(Paragraph(escape(line),styles["A"]))
SimpleDocTemplate(str(ROOT/"docs/VIVA_QA.pdf"),pagesize=A4,rightMargin=17*mm,leftMargin=17*mm,topMargin=16*mm,bottomMargin=16*mm).build(story)
print("Created viva DOCX and PDF.")
