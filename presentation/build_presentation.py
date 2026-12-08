"""Generate a project presentation with actual experimental results."""
from pathlib import Path
import sys
import json,pandas as pd,joblib
from pptx import Presentation
from pptx.util import Inches,Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN,MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
prs=Presentation(); prs.slide_width=Inches(13.333); prs.slide_height=Inches(7.5)
NAVY=RGBColor(7,26,45); BLUE=RGBColor(28,112,180); CYAN=RGBColor(55,181,211); INK=RGBColor(28,49,68); GREY=RGBColor(102,122,140); WHITE=RGBColor(255,255,255)

def blank(bg=WHITE):
    """Add a blank slide with the requested solid background color."""
    s=prs.slides.add_slide(prs.slide_layouts[6])
    fill=s.background.fill; fill.solid(); fill.fore_color.rgb=bg
    return s

def textbox(s,x,y,w,h,text,size=18,color=INK,bold=False,font="Aptos",align=None):
    """Place a consistently styled, optionally aligned text box on a slide."""
    box=s.shapes.add_textbox(Inches(x),Inches(y),Inches(w),Inches(h))
    tf=box.text_frame; tf.word_wrap=True; tf.margin_left=Inches(.08); tf.margin_right=Inches(.08)
    tf.margin_top=Inches(.04); tf.margin_bottom=Inches(.04)
    p=tf.paragraphs[0]; p.text=text; p.font.name=font;p.font.size=Pt(size);p.font.bold=bold;p.font.color.rgb=color
    if align is not None:p.alignment=align
    return box

def title(s,heading,sub=None):
    """Add the standard heading, optional subtitle, and accent line."""
    textbox(s,.55,.25,12.2,.55,heading,26,NAVY,True)
    if sub:textbox(s,.58,.85,12,.4,sub,11,GREY)
    sh=s.shapes.add_shape(MSO_SHAPE.RECTANGLE,Inches(.58),Inches(1.28),Inches(1.05),Inches(.05))
    sh.fill.solid();sh.fill.fore_color.rgb=CYAN;sh.line.fill.background()

def bullets(s,items,x=.8,y=1.65,w=11.8,h=5.3,size=18):
    """Place a vertically spaced bullet list within the requested slide region."""
    box=s.shapes.add_textbox(Inches(x),Inches(y),Inches(w),Inches(h)); tf=box.text_frame;tf.word_wrap=True
    tf.margin_left=Inches(.08);tf.margin_right=Inches(.08)
    for i,item in enumerate(items):
        p=tf.paragraphs[0] if i==0 else tf.add_paragraph()
        p.text="• "+item;p.font.name="Aptos";p.font.size=Pt(size);p.font.color.rgb=INK;p.space_after=Pt(12)

def image_slide(heading,path,sub=None):
    """Add a report figure to a titled slide or explain when the figure is missing."""
    s=blank();title(s,heading,sub)
    p=Path(path)
    if p.exists():
        pic=s.shapes.add_picture(str(p),Inches(.8),Inches(1.55),width=Inches(11.7))
        if pic.height>Inches(5.5):
            pic.height=Inches(5.5)
            pic.width=Inches(11.7)
    else: bullets(s,[f"Figure not available: {p}"])
    return s

# 1 Cover
s=blank(NAVY)
textbox(s,.8,1.0,11.8,1.7,"INTEGRATED URBAN RISK ANALYTICS\nAND RESOURCE PRIORITIZATION SYSTEM",30,WHITE,True)
textbox(s,.85,3.25,10.8,.7,"State DOT · Transportation Management Center decision support",20,CYAN,True)
textbox(s,.85,4.5,10.8,1.0,"B.Tech II-I (KR24) · SDC-I · A.Y. 2026–27\nDataset-driven severity prediction, risk profiling and human-approved DOT resource allocation",15,WHITE)
textbox(s,.85,6.65,11,.35,"Academic prototype · Manual incident entry · No autonomous dispatch",10,RGBColor(180,198,214))

# 2 Problem
s=blank();title(s,"Problem identification","TMC operators need a structured way to combine incident context and DOT resource information.")
bullets(s,["Incident information arrives through existing channels and is manually entered by operators.","Historical accident patterns can provide context, but are not a substitute for field assessment.","Resource recommendations must consider availability and operational constraints.","The system must preserve human authority over every real resource allocation.","This prototype does not receive live traffic feeds or control external emergency agencies."])

# 3 Objectives
s=blank();title(s,"Project objectives")
bullets(s,["Inspect the uploaded dataset before modelling.","Predict the documented reported traffic-impact Severity target.","Compare supervised algorithms using macro F1, balanced accuracy and class-wise recall.","Discover historical risk profiles without using Severity as a clustering input.","Explain model behaviour with SHAP and feature importance.","Integrate incident CRUD, priority scoring, DOT inventory, recommendations, approvals and intervention history."])

# 4 Dataset
s=blank();title(s,"Dataset overview","Primary source of truth: uploaded US_Accidents_March23_sampled_500k.csv")
bullets(s,["500,000 records · 46 columns · approximately 188 MiB.","2016-01-14 to 2023-03-31 · 49 US states.","Severity classes 1–4; class 2 accounts for 79.63% of records.","Start coordinates are complete; end coordinates are 44.08% missing.","No duplicate IDs or duplicate complete rows detected.","Severity represents reported traffic impact, not verified injury or fatality severity."],size=16)

# 5 Severity chart
image_slide("Target distribution",ROOT/"reports/eda/severity_distribution.png","Strong class imbalance motivates macro F1 and balanced accuracy.")

# 6 Architecture
image_slide("System architecture",ROOT/"docs/diagrams/architecture.png","Historical model-training path and operational application path are separated.")

# 7 DFD
image_slide("Incident data-flow",ROOT/"docs/diagrams/data_flow.png","Manual registration → ML assessment → priority → recommendation → human approval → allocation.")

# 8 Leakage and methodology
s=blank();title(s,"Modelling methodology and leakage prevention")
bullets(s,["Stratified train/test split: 400,000 training-partition rows and 100,000 untouched test rows.","A separate 80,000-row validation partition selects algorithms.","Exclude ID, End_Time, End_Lat, End_Lng, Distance(mi) and free-text Description from initial inference.","Derive hour, month, weekday, weekend, rush-hour and night from Start_Time.","Use fitted imputers and encoders; reuse the same preprocessing during inference.","Severity is excluded from clustering inputs."],size=15)

# 9 model comparison
image_slide("Supervised model comparison",ROOT/"reports/modeling/model_macro_f1.png","Algorithm selection used validation macro F1, not test-set performance.")

# 10 final test metrics
s=blank();title(s,"Final supervised model — held-out test","Selected: XGBoost · 100,000 unseen test records")
metrics=json.loads((ROOT/"reports/modeling/final_model_metrics.json").read_text())
vals=[("Accuracy",metrics["accuracy"]),("Macro F1",metrics["macro_f1"]),("Balanced accuracy",metrics["balanced_accuracy"]),("Weighted F1",metrics["weighted_f1"]),("Multiclass ROC-AUC",metrics["roc_auc_ovr_macro"])]
for i,(lab,val) in enumerate(vals):
    x=.85+(i%3)*4.1;y=1.75+(i//3)*2.0
    sh=s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE,Inches(x),Inches(y),Inches(3.6),Inches(1.35))
    sh.fill.solid();sh.fill.fore_color.rgb=RGBColor(237,245,251);sh.line.color.rgb=RGBColor(205,223,237)
    textbox(s,x+.15,y+.15,3.3,.35,lab,12,GREY,True)
    textbox(s,x+.15,y+.55,3.3,.6,f"{val:.4f}",24,BLUE,True)
textbox(s,.9,5.6,11.5,.8,"Minority-class precision is low despite higher recall. Predictions are advisory and must be reviewed by an operator.",14,RGBColor(170,58,58),True)

# 11 confusion matrix
image_slide("Confusion matrix",ROOT/"reports/modeling/confusion_matrix.png","Rows: actual class · Columns: predicted class.")

# 12 clustering comparison
image_slide("Clustering algorithm comparison",ROOT/"reports/clustering/clustering_silhouette.png","K-Means selected for useful profile sizes, stability and direct assignment; DBSCAN's high silhouette included a tiny secondary group.")

# 13 cluster profiles
s=blank();title(s,"Selected historical risk profiles","K-Means · k=2 · 50,000 fitting sample · 8,000 common evaluation rows")
profiles=joblib.load(ROOT/"models/clustering/cluster_assignment.joblib")["cluster_profiles"]
items=[]
for k,v in profiles.items():
    items.append(f"Cluster {k}: {v['name']}\nEvaluation sample: {v['records_in_evaluation_sample']:,} · Mean Severity: {v['mean_severity']:.3f} · Context score: {v['risk_context_score']:.1f} · Common weather: {v['top_weather']}")
bullets(s,items,size=18)
textbox(s,.85,6.25,11,.45,"Mean pairwise adjusted Rand index across seeds 42, 43 and 44: 1.000",13,BLUE,True)

# 14 explainability
image_slide("Model explainability",ROOT/"reports/modeling/shap_importance.png","Global mean absolute SHAP values on a bounded sample; associations are not causal.")

# 15 priority scoring
s=blank();title(s,"Transparent resource-priority score")
bullets(s,["Priority = Σ (normalized criterion score × configured criterion weight).","Severity 30% · operator-reported disruption 25% · geographical context 15%.","Historical cluster profile 15% · weather/environment 10% · accessibility constraints 5%.","All component scores use a 0–100 scale; missing criteria are omitted and remaining weights re-normalized.","Critical ≥80 · High ≥60 · Medium ≥35 · Low <35.","Weight/threshold changes are audited with old/new values, operator and timestamp.","The score is a decision-support ranking, not a probability of future harm."],size=16)

# 16 recommendation / human review
s=blank();title(s,"Hybrid recommendation and allocation workflow")
bullets(s,["ML: reported traffic-impact severity + historical cluster profile.","Rules: incident context, operator observations, priority and current DOT inventory.","Examples: disruption ≥60 → traffic management personnel; disruption ≥70 → diversion signage.","A recommendation is not an allocation.","Authorized personnel approve, modify or reject recommendations.","Approved allocation and release update inventory transactionally and create audit history."],size=16)

# 17 ER
image_slide("Relational database design",ROOT/"docs/diagrams/er_diagram.png","Incidents, assessments, resources, recommendations, allocations, interventions, status history, configuration and rules.")

# 18 dashboard sections
s=blank();title(s,"Operational dashboard — 14 functional sections")
bullets(s,["Executive overview · Incident registration and management · Historical analytics · Severity prediction.","Historical risk profiling · Clustering comparison · Geographic risk analysis and maps.","Incident assessment · Priority scoring · DOT inventory management.","Recommendations and allocation · Intervention and incident history.","Model evaluation · Reports with date/severity/priority/status filters and CSV/PDF/research exports."],size=17)

# 19 testing
s=blank();title(s,"Testing and verification")
bullets(s,["15 automated tests passed using SQLite.","Saved model inference and class probability checks passed.","Incident CRUD, priority configuration and inventory constraints passed.","Human approval, allocation, release and rollback tests passed.","Live HTTP smoke test completed the incident → assessment → recommendation → approval → allocation → intervention → release → close workflow.","Live MySQL integration, cloud deployment and browser visual acceptance remain pending."],size=15)

# 20 limitations
s=blank();title(s,"Limitations and future enhancements")
bullets(s,["500,000-row sample only; no live feed and data ends March 2023.","Target is reported traffic impact, not injury/fatality severity.","Minority-class precision is weak; temporal holdout lacks classes 1 and 3.","Demonstration resource inventory must be replaced with verified DOT data.","Future: independent temporal/geographic validation, model calibration, authentication, authorized feed integrations and expert validation of priority weights."],size=15)

# 21 conclusion
s=blank(NAVY)
textbox(s,.8,.7,11.8,.7,"CONCLUSION",28,WHITE,True)
textbox(s,.85,1.7,11.4,2.4,"An integrated, auditable decision-support prototype connects historical ML analysis with manual TMC incident operations and human-approved DOT resource management.",22,WHITE,True)
textbox(s,.85,5.2,11.4,1.0,"The application preserves human authority, documents uncertainty and separates model predictions from operator-reported operational observations.",15,CYAN)
textbox(s,.85,6.75,11,.3,"Thank you",12,WHITE)

# 22 references
s=blank();title(s,"References")
bullets(s,["Moosavi et al. (2019), A Countrywide Traffic Accident Dataset.","Moosavi et al. (2019), Accident Risk Prediction based on Heterogeneous Sparse Data.","Chen & Guestrin (2016), XGBoost: A Scalable Tree Boosting System.","Ke et al. (2017), LightGBM: A Highly Efficient Gradient Boosting Decision Tree.","Lundberg & Lee (2017), A Unified Approach to Interpreting Model Predictions.","Kaggle US Accidents (2016–2023): kaggle.com/datasets/sobhanmoosavi/us-accidents.","Scikit-learn, FastAPI and SQLAlchemy official documentation."],size=15)

out=ROOT/"presentation/PROJECT_PRESENTATION.pptx"
prs.save(out)
print(out)
