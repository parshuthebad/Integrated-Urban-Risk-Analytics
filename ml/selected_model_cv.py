"""Recompute selected-model CV using the same balanced sample weights as final XGBoost training."""
import json,sys
from pathlib import Path
import numpy as np,joblib
from sklearn.base import clone
from sklearn.model_selection import train_test_split,StratifiedKFold
from sklearn.metrics import f1_score
from sklearn.utils.class_weight import compute_sample_weight
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ml.common import load_dataset,engineer_features

def main():
    """Measure cross-validation performance for the selected supervised model."""
    raw,y=load_dataset("data/raw/US_Accidents_March23_sampled_500k.csv"); X=engineer_features(raw)
    Xtrain,_,ytrain,_=train_test_split(X,y,test_size=.2,random_state=42,stratify=y)
    Xfit,_,yfit,_=train_test_split(Xtrain,ytrain,test_size=.2,random_state=43,stratify=ytrain)
    Xcmp,_,ycmp,_=train_test_split(Xfit,yfit,train_size=50000,random_state=42,stratify=yfit)
    Xcv,_,ycv,_=train_test_split(Xcmp,ycmp,train_size=30000,random_state=43,stratify=ycmp)
    template=joblib.load("models/supervised/severity_pipeline.joblib")
    scores=[]
    for tr,va in StratifiedKFold(3,shuffle=True,random_state=42).split(Xcv,ycv):
        model=clone(template); yf=ycv.iloc[tr]
        model.fit(Xcv.iloc[tr],yf.to_numpy()-1,model__sample_weight=compute_sample_weight("balanced",yf))
        pred=model.predict(Xcv.iloc[va])+1
        scores.append(float(f1_score(ycv.iloc[va],pred,average="macro",zero_division=0)))
    result={"fold_macro_f1":scores,"mean_macro_f1":float(np.mean(scores)),
      "std_macro_f1":float(np.std(scores)),"validation_rows":len(Xcv),"folds":3,
      "sample_weighting":"balanced sample weights applied independently inside each training fold"}
    path=Path("reports/modeling/final_model_metrics.json"); metrics=json.loads(path.read_text())
    metrics["selected_model_cross_validation"]=result; path.write_text(json.dumps(metrics,indent=2))
    print(json.dumps(result,indent=2))
if __name__=="__main__": main()
