"""Reproduce the LightGBM tuning experiment and record actual search runtime."""
import sys,time,json
from pathlib import Path
import pandas as pd
from sklearn.model_selection import train_test_split,RandomizedSearchCV,StratifiedKFold
from sklearn.pipeline import Pipeline
from lightgbm import LGBMClassifier
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ml.common import load_dataset,engineer_features
from ml.train_supervised import build_preprocessor,metrics,SEED

def main():
    """Search LightGBM settings using training-only cross-validation."""
    raw,y=load_dataset("data/raw/US_Accidents_March23_sampled_500k.csv"); X=engineer_features(raw)
    Xtrain,Xtest,ytrain,ytest=train_test_split(X,y,test_size=.2,random_state=SEED,stratify=y)
    Xfit,Xval,yfit,yval=train_test_split(Xtrain,ytrain,test_size=.2,random_state=SEED+1,stratify=ytrain)
    if len(Xfit)>50000: Xcmp,_,ycmp,_=train_test_split(Xfit,yfit,train_size=50000,random_state=SEED,stratify=yfit)
    else: Xcmp,ycmp=Xfit,yfit
    estimator=Pipeline([("preprocess",build_preprocessor()),("model",LGBMClassifier(
      objective="multiclass",class_weight="balanced",verbosity=-1,n_jobs=-1,random_state=SEED))])
    search=RandomizedSearchCV(estimator,{
      "model__n_estimators":[250,400,550],"model__learning_rate":[.03,.05,.08],
      "model__num_leaves":[15,31,47],"model__min_child_samples":[20,50,100]},
      n_iter=4,scoring="f1_macro",cv=StratifiedKFold(2,shuffle=True,random_state=SEED),
      random_state=SEED,n_jobs=1,verbose=0)
    start=time.time(); search.fit(Xcmp,ycmp); elapsed=time.time()-start
    pred=search.best_estimator_.predict(Xval)
    m=metrics(yval,pred,elapsed); m["model"]="LightGBM_Tuned"
    path=Path("reports/modeling/supervised_model_comparison.csv")
    df=pd.read_csv(path); df.loc[df.model=="LightGBM_Tuned",list(m.keys())]=list(m.values())
    df.to_csv(path,index=False)
    mp=Path("reports/modeling/final_model_metrics.json")
    report=json.loads(mp.read_text()); report["hyperparameter_search"]["runtime_seconds"]=elapsed
    report["hyperparameter_search"]["best_params"]=search.best_params_
    report["hyperparameter_search"]["best_cv_macro_f1"]=float(search.best_score_)
    mp.write_text(json.dumps(report,indent=2))
    print(json.dumps({"runtime_seconds":elapsed,"best_params":search.best_params_,"best_cv_macro_f1":search.best_score_,"validation_metrics":m},indent=2))
if __name__=="__main__": main()
