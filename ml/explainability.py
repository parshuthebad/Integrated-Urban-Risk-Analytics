"""Generate global feature importance and a bounded SHAP explanation sample."""
import argparse,json
from pathlib import Path
import numpy as np,pandas as pd,joblib
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ml.common import load_dataset,engineer_features

def main():
    """Generate bounded-sample feature explanations for the saved severity model."""
    ap=argparse.ArgumentParser()
    ap.add_argument("--input",default="data/raw/US_Accidents_March23_sampled_500k.csv")
    ap.add_argument("--model",default="models/supervised/severity_pipeline.joblib")
    ap.add_argument("--output-dir",default="reports/modeling")
    a=ap.parse_args()
    out=Path(a.output_dir); out.mkdir(parents=True,exist_ok=True)
    raw,y=load_dataset(a.input)
    X=engineer_features(raw).sample(min(1000,len(raw)),random_state=42)
    pipe=joblib.load(a.model); prep=pipe.named_steps["preprocess"]; model=pipe.named_steps["model"]
    z=prep.transform(X)
    names=prep.get_feature_names_out()
    if hasattr(model,"feature_importances_"):
        imp=model.feature_importances_
        pd.DataFrame({"feature":names,"importance":imp}).sort_values("importance",ascending=False).to_csv(out/"feature_importance.csv",index=False)
    result={"shap_status":"pending","sample_rows":len(X)}
    try:
        import shap
        import matplotlib.pyplot as plt
        explainer=shap.TreeExplainer(model)
        values=explainer.shap_values(z[:min(300,len(X))])
        if isinstance(values,list):
            mean_abs=np.mean([np.abs(v).mean(axis=0) for v in values],axis=0)
        elif np.asarray(values).ndim==3:
            mean_abs=np.abs(values).mean(axis=(0,2))
        else:
            mean_abs=np.abs(values).mean(axis=0)
        pd.DataFrame({"feature":names,"mean_abs_shap":mean_abs}).sort_values("mean_abs_shap",ascending=False).to_csv(out/"shap_global_importance.csv",index=False)
        result={"shap_status":"completed","sample_rows":min(300,len(X)),"note":"Global mean absolute SHAP values; associations are not causal."}
    except Exception as exc:
        result={"shap_status":"not_completed","reason":str(exc),"note":"Feature importance remains available if model exposes it."}
    (out/"explainability_status.json").write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))
if __name__=="__main__": main()
