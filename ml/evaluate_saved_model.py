"""Re-evaluate the persisted final pipeline on the fixed untouched stratified test split."""
import argparse,json,sys
from pathlib import Path
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.metrics import (accuracy_score,precision_score,recall_score,f1_score,
 balanced_accuracy_score,classification_report,confusion_matrix,roc_auc_score)
import joblib
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ml.common import load_dataset,engineer_features

def main():
    """Evaluate the saved pipeline only when the requested data is a valid holdout."""
    ap=argparse.ArgumentParser()
    ap.add_argument("--input",default="data/raw/US_Accidents_March23_sampled_500k.csv")
    ap.add_argument("--model",default="models/supervised/severity_pipeline.joblib")
    ap.add_argument("--metrics",default="reports/modeling/final_model_metrics.json")
    a=ap.parse_args()
    path=Path(a.metrics)
    previous=json.loads(path.read_text()) if path.exists() else {}
    if previous.get("deployment_fit_scope")=="all_valid_input_rows":
        ap.error("This model was refit on every row in the input dataset after evaluation. Re-evaluating it on that same dataset would leak the test rows; use an independent holdout dataset.")
    raw,y=load_dataset(a.input); X=engineer_features(raw)
    _,X_test,_,y_test=train_test_split(X,y,test_size=.20,random_state=42,stratify=y)
    pipe=joblib.load(a.model); model_name=pipe.named_steps["model"].__class__.__name__
    pred=pipe.predict(X_test)
    if model_name=="XGBClassifier": pred=pred+1
    probs=pipe.predict_proba(X_test)
    target=y_test.to_numpy()-1 if model_name=="XGBClassifier" else y_test.to_numpy()
    labels=[0,1,2,3] if model_name=="XGBClassifier" else [1,2,3,4]
    metrics={"accuracy":float(accuracy_score(y_test,pred)),
      "precision_macro":float(precision_score(y_test,pred,average="macro",zero_division=0)),
      "recall_macro":float(recall_score(y_test,pred,average="macro",zero_division=0)),
      "macro_f1":float(f1_score(y_test,pred,average="macro",zero_division=0)),
      "weighted_f1":float(f1_score(y_test,pred,average="weighted",zero_division=0)),
      "balanced_accuracy":float(balanced_accuracy_score(y_test,pred)),
      "roc_auc_ovr_macro":float(roc_auc_score(target,probs,labels=labels,multi_class="ovr",average="macro")),
      "test_records":int(len(y_test)),
      "classification_report":classification_report(y_test,pred,output_dict=True,zero_division=0),
      "confusion_matrix":confusion_matrix(y_test,pred,labels=[1,2,3,4]).tolist(),
      "test_probability_row_sum_min":float(probs.sum(axis=1).min()),
      "test_probability_row_sum_max":float(probs.sum(axis=1).max())}
    previous.update(metrics); path.write_text(json.dumps(previous,indent=2))
    print(json.dumps({k:v for k,v in metrics.items() if k not in ["classification_report","confusion_matrix"]},indent=2))
if __name__=="__main__": main()
