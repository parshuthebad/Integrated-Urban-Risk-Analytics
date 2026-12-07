"""Generate report-ready plots from actual audit and evaluation artefacts."""
import json
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np

def save_bar(x,y,title,xlabel,ylabel,path,rotation=0,horizontal=False):
    """Save a static bar chart, optionally orienting categories horizontally."""
    fig,ax=plt.subplots(figsize=(9,5))
    if horizontal: ax.barh(x,y); ax.set_xlabel(ylabel); ax.set_ylabel(xlabel)
    else: ax.bar(x,y); ax.set_xlabel(xlabel); ax.set_ylabel(ylabel); ax.tick_params(axis="x",rotation=rotation)
    ax.set_title(title); fig.tight_layout(); fig.savefig(path,dpi=160); plt.close(fig)

def main():
    """Regenerate the project's static analysis plots from saved reports."""
    eda=Path("reports/eda"); mod=Path("reports/modeling"); clu=Path("reports/clustering")
    audit=json.loads((eda/"dataset_audit.json").read_text())
    sev=audit["target"]["counts"]
    save_bar(list(sev),list(sev.values()),"Reported traffic-impact severity distribution","Severity class","Records",eda/"severity_distribution.png")
    years=audit["year_counts"]
    save_bar(list(years),list(years.values()),"Accident records by year","Year","Records",eda/"accidents_by_year.png")
    comp=pd.read_csv(mod/"supervised_model_comparison.csv")
    save_bar(comp["model"],comp["macro_f1"],"Classifier comparison on validation data","Model","Macro F1",mod/"model_macro_f1.png",rotation=25)
    metrics=json.loads((mod/"final_model_metrics.json").read_text())
    cm=np.asarray(metrics["confusion_matrix"])
    fig,ax=plt.subplots(figsize=(6,5)); im=ax.imshow(cm)
    ax.set_title("Final model confusion matrix (held-out test)")
    ax.set_xlabel("Predicted severity"); ax.set_ylabel("Actual severity")
    ax.set_xticks(range(4),labels=[1,2,3,4]); ax.set_yticks(range(4),labels=[1,2,3,4])
    for i in range(4):
        for j in range(4): ax.text(j,i,str(cm[i,j]),ha="center",va="center")
    fig.colorbar(im,ax=ax); fig.tight_layout(); fig.savefig(mod/"confusion_matrix.png",dpi=160); plt.close(fig)
    fi=mod/"shap_global_importance.csv"
    if fi.exists():
        d=pd.read_csv(fi).head(15).sort_values("mean_abs_shap")
        save_bar(d["feature"],d["mean_abs_shap"],"Global SHAP feature importance (sample)","Feature","Mean absolute SHAP",mod/"shap_importance.png",horizontal=True)
    c=json.loads((clu/"clustering_comparison.json").read_text())
    rows=[r for r in c["metrics"] if r["silhouette"] is not None]
    save_bar([r["algorithm"]+" "+str(r["parameters"]) for r in rows],[r["silhouette"] for r in rows],
      "Clustering silhouette comparison (shared evaluation sample)","Algorithm / parameters","Silhouette",clu/"clustering_silhouette.png",rotation=35)
    print("Generated EDA, supervised, SHAP and clustering plots.")
if __name__=="__main__": main()
