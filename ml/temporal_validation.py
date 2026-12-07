"""Optional chronological holdout: train through 2022 and test Jan-Mar 2023."""
import json,time,sys,argparse
from pathlib import Path
import numpy as np,pandas as pd,joblib
from sklearn.base import clone
from sklearn.metrics import accuracy_score,balanced_accuracy_score,f1_score,classification_report,confusion_matrix,roc_auc_score
from sklearn.utils.class_weight import compute_sample_weight
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ml.common import load_dataset,engineer_features

def main():
    """Evaluate model behavior on a chronological holdout separate from random splits."""
    ap=argparse.ArgumentParser()
    ap.add_argument("--input",default="data/raw/US_Accidents_March23_sampled_500k.csv")
    ap.add_argument("--model",default="models/supervised/severity_pipeline.joblib")
    a=ap.parse_args()
    raw,y=load_dataset(a.input)
    ts=pd.to_datetime(raw["Start_Time"],errors="coerce",format="mixed")
    train=ts<pd.Timestamp("2023-01-01"); test=ts>=pd.Timestamp("2023-01-01")
    X=engineer_features(raw); Xtr=X.loc[train]; Xte=X.loc[test]; ytr=y.loc[train]; yte=y.loc[test]
    if len(Xte)==0: raise ValueError("No 2023 rows for temporal validation.")
    template=joblib.load(a.model)
    model=clone(template); start=time.time()
    model.fit(Xtr,ytr.to_numpy()-1,model__sample_weight=compute_sample_weight("balanced",ytr))
    fit_seconds=time.time()-start
    pred=model.predict(Xte)+1; probs=model.predict_proba(Xte)
    report={"experiment":"Train Start_Time before 2023-01-01; test Start_Time on/after 2023-01-01",
      "train_records":len(ytr),"test_records":len(yte),"train_period":[str(ts[train].min()),str(ts[train].max())],
      "test_period":[str(ts[test].min()),str(ts[test].max())],"fit_seconds":fit_seconds,
      "accuracy":float(accuracy_score(yte,pred)),"macro_f1":float(f1_score(yte,pred,average="macro",zero_division=0)),
      "balanced_accuracy":float(balanced_accuracy_score(yte,pred)),
      "classification_report":classification_report(yte,pred,output_dict=True,zero_division=0),
      "confusion_matrix":confusion_matrix(yte,pred,labels=[1,2,3,4]).tolist(),
      "test_severity_distribution":{str(k):int(v) for k,v in yte.value_counts().sort_index().items()},
      "warning":"Only Jan-Mar 2023 is available in this uploaded sample; temporal results are a short-window stress test, not a full future-year validation."}
    if set(yte.unique())=={1,2,3,4}:
        try: report["roc_auc_ovr_macro"]=float(roc_auc_score(yte.to_numpy()-1,probs,labels=[0,1,2,3],multi_class="ovr",average="macro"))
        except Exception as exc: report["roc_auc_ovr_macro"]=None; report["roc_auc_note"]=str(exc)
    else:
        report["roc_auc_ovr_macro"]=None
        report["roc_auc_note"]="ROC-AUC omitted because the temporal holdout does not contain all four target classes."
        report["temporal_holdout_classes_present"]=sorted(int(v) for v in yte.unique())
    Path("reports/modeling/temporal_validation.json").write_text(json.dumps(report,indent=2))
    print(json.dumps({k:v for k,v in report.items() if k not in ["classification_report","confusion_matrix"]},indent=2))
if __name__=="__main__": main()
