"""Build editable DOCX and PDF versions of the academic report."""
from pathlib import Path
import re,html
from docx import Document
from docx.shared import Inches,Pt,RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_SECTION
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.units import mm
from reportlab.platypus import (SimpleDocTemplate,Paragraph,Spacer,PageBreak,Image,Table,TableStyle,KeepTogether)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from xml.sax.saxutils import escape

ROOT=Path(__file__).resolve().parents[1]
MD=ROOT/"docs/PROJECT_REPORT.md"
FIGS=[
 ("Architecture",ROOT/"docs/diagrams/architecture.png"),
 ("Data-flow diagram",ROOT/"docs/diagrams/data_flow.png"),
 ("Use-case diagram",ROOT/"docs/diagrams/use_case.png"),
 ("ER diagram",ROOT/"docs/diagrams/er_diagram.png"),
 ("Final test confusion matrix",ROOT/"reports/modeling/confusion_matrix.png"),
 ("Global SHAP importance",ROOT/"reports/modeling/shap_importance.png"),
 ("Clustering silhouette comparison",ROOT/"reports/clustering/clustering_silhouette.png"),
 ("Classifier validation comparison",ROOT/"reports/modeling/model_macro_f1.png"),
 ("Historical severity distribution",ROOT/"reports/eda/severity_distribution.png"),
]

def parse_table(lines):
    """Convert Markdown table lines into rows, dropping separator rows."""
    rows=[]
    for line in lines:
        if not line.strip().startswith("|"): continue
        cells=[x.strip() for x in line.strip().strip("|").split("|")]
        if cells and all(re.fullmatch(r":?-{3,}:?",x or "-") for x in cells): continue
        rows.append(cells)
    return rows

def inline_md(s):
    """Translate the report's basic Markdown formatting into ReportLab markup."""
    s=escape(s)
    s=re.sub(r"`([^`]+)`",r"<font name='Courier'>\1</font>",s)
    s=re.sub(r"\*\*(.+?)\*\*",r"<b>\1</b>",s)
    s=re.sub(r"\*(.+?)\*",r"<i>\1</i>",s)
    s=re.sub(r"\[([^\]]+)\]\(([^)]+)\)",r"\1 (\2)",s)
    return s

def build_docx():
    """Build the editable Word report from the project Markdown report and figures."""
    doc=Document()
    sec=doc.sections[0]
    sec.top_margin=Inches(.7); sec.bottom_margin=Inches(.7); sec.left_margin=Inches(.8); sec.right_margin=Inches(.8)
    styles=doc.styles
    styles["Normal"].font.name="Aptos"; styles["Normal"].font.size=Pt(9)
    for h,size in [("Heading 1",16),("Heading 2",13),("Heading 3",11)]:
        styles[h].font.name="Aptos Display"; styles[h].font.size=Pt(size); styles[h].font.color.rgb=RGBColor(16,54,83)
    title=doc.add_paragraph(); title.alignment=WD_ALIGN_PARAGRAPH.CENTER
    r=title.add_run("INTEGRATED URBAN RISK ANALYTICS\nAND RESOURCE PRIORITIZATION SYSTEM")
    r.bold=True; r.font.size=Pt(22); r.font.color.rgb=RGBColor(7,35,60)
    sub=doc.add_paragraph(); sub.alignment=WD_ALIGN_PARAGRAPH.CENTER
    sub.add_run("B.Tech II-I (KR24) · SDC-I · A.Y. 2026–27\nState Department of Transportation · Transportation Management Center").font.size=Pt(12)
    doc.add_page_break()
    lines=MD.read_text().splitlines()
    i=0
    while i<len(lines):
        line=lines[i].strip()
        if not line or line=="---": i+=1; continue
        if line.startswith("# "):
            doc.add_heading(line[2:],level=1); i+=1; continue
        if line.startswith("## "):
            doc.add_heading(line[3:],level=2); i+=1; continue
        if line.startswith("### "):
            doc.add_heading(line[4:],level=3); i+=1; continue
        if line.startswith("|"):
            group=[]
            while i<len(lines) and lines[i].strip().startswith("|"):
                group.append(lines[i]); i+=1
            rows=parse_table(group)
            if rows:
                tbl=doc.add_table(rows=0,cols=len(rows[0])); tbl.style="Light Shading Accent 1"
                for row in rows:
                    cells=tbl.add_row().cells
                    for j,val in enumerate(row[:len(cells)]): cells[j].text=val
            continue
        if line.startswith("- ") or re.match(r"^\d+\.\s",line):
            p=doc.add_paragraph(style="List Bullet" if line.startswith("- ") else "List Number")
            p.add_run(line[2:] if line.startswith("- ") else re.sub(r"^\d+\.\s","",line))
            i+=1; continue
        if line.startswith("> "):
            p=doc.add_paragraph(); r=p.add_run(line[2:]); r.italic=True; r.font.color.rgb=RGBColor(90,105,120)
            i+=1; continue
        if line.startswith("```"):
            i+=1; code=[]
            while i<len(lines) and not lines[i].strip().startswith("```"):
                code.append(lines[i]); i+=1
            p=doc.add_paragraph()
            run=p.add_run("\n".join(code)); run.font.name="Menlo"; run.font.size=Pt(8)
            i+=1; continue
        if line.startswith("$$") or line.startswith("\\["):
            p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER
            p.add_run(line.replace("$$","").replace("\\[","").replace("\\]","")).italic=True
            i+=1; continue
        p=doc.add_paragraph(line)
        p.paragraph_format.space_after=Pt(4)
        i+=1
    doc.add_page_break()
    doc.add_heading("Figures and diagrams",level=1)
    for caption,path in FIGS:
        if path.exists():
            p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER
            p.add_run(caption).bold=True
            doc.add_picture(str(path),width=Inches(6.0))
            doc.paragraphs[-1].alignment=WD_ALIGN_PARAGRAPH.CENTER
    # Header and footer
    for section in doc.sections:
        section.header.paragraphs[0].text="INTEGRATED URBAN RISK ANALYTICS · SDC-I"
        section.footer.paragraphs[0].alignment=WD_ALIGN_PARAGRAPH.CENTER
        section.footer.paragraphs[0].text="Academic decision-support prototype · "
        fld=OxmlElement("w:fldSimple"); fld.set(qn("w:instr"),"PAGE")
        section.footer.paragraphs[0]._p.append(fld)
    out=ROOT/"docs/PROJECT_REPORT.docx"; doc.save(out); return out

def build_pdf():
    """Build a print-ready PDF using the same report text, tables, and figures."""
    font_regular="/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    font_bold="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    if Path(font_regular).exists():
        pdfmetrics.registerFont(TTFont("DV",font_regular)); pdfmetrics.registerFont(TTFont("DV-Bold",font_bold))
        basefont="DV"; boldfont="DV-Bold"
    else: basefont="Helvetica"; boldfont="Helvetica-Bold"
    styles=getSampleStyleSheet()
    styles.add(ParagraphStyle(name="BodyX",parent=styles["BodyText"],fontName=basefont,fontSize=8.2,leading=11,spaceAfter=5))
    styles.add(ParagraphStyle(name="H1X",parent=styles["Heading1"],fontName=boldfont,fontSize=16,leading=19,textColor=colors.HexColor("#103653"),spaceBefore=10,spaceAfter=8))
    styles.add(ParagraphStyle(name="H2X",parent=styles["Heading2"],fontName=boldfont,fontSize=12,leading=15,textColor=colors.HexColor("#164f78"),spaceBefore=8,spaceAfter=5))
    styles.add(ParagraphStyle(name="H3X",parent=styles["Heading3"],fontName=boldfont,fontSize=10,leading=13,textColor=colors.HexColor("#275f82"),spaceBefore=6,spaceAfter=4))
    styles.add(ParagraphStyle(name="CodeX",parent=styles["Code"],fontName="Courier",fontSize=7,leading=9,leftIndent=8,backColor=colors.HexColor("#f2f5f8"),spaceAfter=6))
    story=[Spacer(1,25*mm),Paragraph("INTEGRATED URBAN RISK ANALYTICS<br/>AND RESOURCE PRIORITIZATION SYSTEM",ParagraphStyle(name="TitleX",parent=styles["Title"],fontName=boldfont,fontSize=22,leading=28,alignment=TA_CENTER,textColor=colors.HexColor("#082b49"))),Spacer(1,8*mm),Paragraph("B.Tech II-I (KR24) · SDC-I · A.Y. 2026–27<br/>State Department of Transportation · Transportation Management Center",ParagraphStyle(name="SubX",parent=styles["BodyText"],fontName=basefont,fontSize=11,leading=16,alignment=TA_CENTER)),PageBreak()]
    lines=MD.read_text().splitlines(); i=0
    while i<len(lines):
        line=lines[i].strip()
        if not line or line=="---": i+=1; continue
        if line.startswith("# "): story.append(Paragraph(inline_md(line[2:]),styles["H1X"])); i+=1; continue
        if line.startswith("## "): story.append(Paragraph(inline_md(line[3:]),styles["H2X"])); i+=1; continue
        if line.startswith("### "): story.append(Paragraph(inline_md(line[4:]),styles["H3X"])); i+=1; continue
        if line.startswith("|"):
            group=[]
            while i<len(lines) and lines[i].strip().startswith("|"): group.append(lines[i]); i+=1
            rows=parse_table(group)
            if rows:
                data=[[Paragraph(inline_md(c),ParagraphStyle(name="CellX",fontName=boldfont if r==0 else basefont,fontSize=6.8,leading=8)) for c in row] for r,row in enumerate(rows)]
                ncols=max(len(r) for r in data); widths=[(A4[0]-34*mm)/ncols]*ncols
                t=Table(data,colWidths=widths,repeatRows=1,hAlign="LEFT")
                t.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#dceaf5")),("GRID",(0,0),(-1,-1),.3,colors.HexColor("#b7c7d4")),("VALIGN",(0,0),(-1,-1),"TOP"),("LEFTPADDING",(0,0),(-1,-1),4),("RIGHTPADDING",(0,0),(-1,-1),4),("TOPPADDING",(0,0),(-1,-1),3),("BOTTOMPADDING",(0,0),(-1,-1),3)]))
                story.extend([t,Spacer(1,4)])
            continue
        if line.startswith("```"):
            i+=1; code=[]
            while i<len(lines) and not lines[i].strip().startswith("```"): code.append(lines[i]); i+=1
            story.append(Paragraph("<br/>".join(escape(x) for x in code),styles["CodeX"])); i+=1; continue
        if line.startswith("- ") or re.match(r"^\d+\.\s",line):
            text=line[2:] if line.startswith("- ") else re.sub(r"^\d+\.\s","",line)
            story.append(Paragraph("• "+inline_md(text),styles["BodyX"])); i+=1; continue
        if line.startswith("> "):
            story.append(Paragraph("<i>"+inline_md(line[2:])+"</i>",styles["BodyX"])); i+=1; continue
        story.append(Paragraph(inline_md(line),styles["BodyX"])); i+=1
    story.append(PageBreak()); story.append(Paragraph("Figures and diagrams",styles["H1X"]))
    for caption,path in FIGS:
        if path.exists():
            story.append(Paragraph(caption,styles["H2X"]))
            img=Image(str(path)); maxw=A4[0]-35*mm; maxh=175*mm
            scale=min(maxw/img.imageWidth,maxh/img.imageHeight)
            img.drawWidth*=scale; img.drawHeight*=scale
            story.extend([img,Spacer(1,6)])
    # Draw a consistent prototype label and page number on every PDF page.
    def footer(canvas,doc):
        """Draw the report footer and current page number."""
        canvas.saveState(); canvas.setFont(basefont,7); canvas.setFillColor(colors.grey)
        canvas.drawCentredString(A4[0]/2,10*mm,f"Academic decision-support prototype · Page {doc.page}")
        canvas.restoreState()
    out=ROOT/"docs/PROJECT_REPORT.pdf"
    pdf=SimpleDocTemplate(str(out),pagesize=A4,rightMargin=17*mm,leftMargin=17*mm,topMargin=16*mm,bottomMargin=18*mm,title="Integrated Urban Risk Analytics and Resource Prioritization System")
    pdf.build(story,onFirstPage=footer,onLaterPages=footer)
    return out

if __name__=="__main__":
    print(build_docx()); print(build_pdf())
