"""Compare classifiers on a common stratified sample; refit the winner on all training rows."""
from __future__ import annotations
import argparse, gc, json, time, warnings
from pathlib import Path
import numpy as np
import pandas as pd
import joblib
from sklearn.model_selection import train_test_split, RandomizedSearchCV, StratifiedKFold, cross_val_score
from sklearn.base import clone
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.metrics import (accuracy_score, precision_score, recall_score, f1_score,
    balanced_accuracy_score, classification_report, confusion_matrix, roc_auc_score)
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.utils.class_weight import compute_sample_weight
from lightgbm import LGBMClassifier
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ml.common import load_dataset, engineer_features, NUMERIC, CATEGORICAL, BOOLEAN

SEED=42

def build_preprocessor():
    """Build imputing, scaling, and one-hot encoding steps shared by classifiers."""
    num=Pipeline([("imputer",SimpleImputer(strategy="median",add_indicator=True)),("scale",StandardScaler())])
    cat=Pipeline([("imputer",SimpleImputer(strategy="most_frequent")),("onehot",OneHotEncoder(handle_unknown="ignore",min_frequency=50))])
    bool_pipe=Pipeline([("imputer",SimpleImputer(strategy="most_frequent"))])
    return ColumnTransformer([("num",num,NUMERIC),("cat",cat,CATEGORICAL),("bool",bool_pipe,BOOLEAN)],remainder="drop")

def metrics(y_true,y_pred,elapsed):
    """Return the common evaluation metrics used to compare candidate models."""
    return {"accuracy":float(accuracy_score(y_true,y_pred)),
      "precision_macro":float(precision_score(y_true,y_pred,average="macro",zero_division=0)),
      "recall_macro":float(recall_score(y_true,y_pred,average="macro",zero_division=0)),
      "macro_f1":float(f1_score(y_true,y_pred,average="macro",zero_division=0)),
      "weighted_f1":float(f1_score(y_true,y_pred,average="weighted",zero_division=0)),
      "balanced_accuracy":float(balanced_accuracy_score(y_true,y_pred)),
      "training_seconds":float(elapsed)}

def main():
    """Compare classifiers, evaluate on a held-out test set, and save the winner."""
    ap=argparse.ArgumentParser()
    ap.add_argument("--input",default="data/raw/US_Accidents_March23_sampled_500k.csv")
    ap.add_argument("--compare-rows",type=int,default=120000)
    ap.add_argument("--refit-all-rows",action="store_true",
        help="After untouched test evaluation, refit the deployable model on every valid input row.")
    ap.add_argument("--output-dir",default="reports/modeling")
    ap.add_argument("--model-dir",default="models/supervised")
    a=ap.parse_args()
    out=Path(a.output_dir); out.mkdir(parents=True,exist_ok=True)
    model_dir=Path(a.model_dir); model_dir.mkdir(parents=True,exist_ok=True)
    raw,y=load_dataset(a.input)
    X=engineer_features(raw)
    del raw
    X_train_full,X_test,y_train_full,y_test=train_test_split(X,y,test_size=.20,random_state=SEED,stratify=y)
    del X
    # A separate validation partition selects algorithms; the final test partition stays untouched.
    X_fit,X_val,y_fit,y_val=train_test_split(X_train_full,y_train_full,test_size=.20,
        random_state=SEED+1,stratify=y_train_full)
    if len(X_fit)>a.compare_rows:
        X_cmp,_,y_cmp,_=train_test_split(X_fit,y_fit,train_size=a.compare_rows,
            random_state=SEED,stratify=y_fit)
    else: X_cmp,y_cmp=X_fit,y_fit
    pre=build_preprocessor()
    models={
      "LogisticRegression":LogisticRegression(max_iter=500,class_weight="balanced",solver="saga",n_jobs=-1,random_state=SEED),
      "DecisionTree":DecisionTreeClassifier(max_depth=24,min_samples_leaf=10,class_weight="balanced",random_state=SEED),
      "RandomForest":RandomForestClassifier(n_estimators=180,max_depth=24,min_samples_leaf=5,
          class_weight="balanced_subsample",n_jobs=-1,random_state=SEED),
      "LightGBM":LGBMClassifier(objective="multiclass",n_estimators=450,learning_rate=.05,
          num_leaves=31,max_depth=-1,class_weight="balanced",verbosity=-1,n_jobs=-1,random_state=SEED)
    }
    try:
        from xgboost import XGBClassifier
        models["XGBoost"]=XGBClassifier(objective="multi:softprob",num_class=4,n_estimators=300,
            max_depth=8,learning_rate=.06,subsample=.85,colsample_bytree=.85,
            tree_method="hist",eval_metric="mlogloss",n_jobs=-1,random_state=SEED)
    except Exception as exc:
        warnings.warn(f"XGBoost comparison skipped: {exc}")
    rows=[]; fitted={}
    for name,est in models.items():
        pipe=Pipeline([("preprocess",build_preprocessor()),("model",est)])
        t=time.time()
        fit_kwargs={}
        if name=="XGBoost":
            # XGBoost uses zero-based class IDs; reported severities are one-based.
            fit_kwargs["model__sample_weight"]=compute_sample_weight("balanced",y_cmp)
            pipe.fit(X_cmp,y_cmp.to_numpy()-1,**fit_kwargs)
            pred=pipe.predict(X_val)+1
        else:
            pipe.fit(X_cmp,y_cmp,**fit_kwargs)
            pred=pipe.predict(X_val)
        m=metrics(y_val,pred,time.time()-t); m["model"]=name
        rows.append(m); fitted[name]=pipe
        print(name,m,flush=True)
    # Small, explicit tuning experiment on LightGBM using training-only data.
    lgbm_search=None
    if "LightGBM" in models:
        tune_n=min(60000,len(X_cmp))
        if tune_n < len(X_cmp):
            Xt,_,yt,_=train_test_split(X_cmp,y_cmp,train_size=tune_n,random_state=SEED,stratify=y_cmp)
        else:
            Xt,yt=X_cmp,y_cmp
        tune_pipe=Pipeline([("preprocess",build_preprocessor()),("model",LGBMClassifier(
            objective="multiclass",class_weight="balanced",verbosity=-1,n_jobs=-1,random_state=SEED))])
        search=RandomizedSearchCV(tune_pipe,{
            "model__n_estimators":[250,400,550],
            "model__learning_rate":[.03,.05,.08],
            "model__num_leaves":[15,31,47],
            "model__min_child_samples":[20,50,100]},
            n_iter=4,scoring="f1_macro",cv=StratifiedKFold(2,shuffle=True,random_state=SEED),
            random_state=SEED,n_jobs=1,verbose=1)
        tune_start=time.time()
        search.fit(Xt,yt)
        tune_elapsed=time.time()-tune_start
        lgbm_search={"best_params":search.best_params_,"best_cv_macro_f1":float(search.best_score_),
                     "runtime_seconds":tune_elapsed}
        tuned=search.best_estimator_
        pred=tuned.predict(X_val)
        m=metrics(y_val,pred,tune_elapsed); m["model"]="LightGBM_Tuned"; rows.append(m)
        fitted["LightGBM_Tuned"]=tuned
    results=pd.DataFrame(rows).sort_values(["macro_f1","balanced_accuracy"],ascending=False)
    results.to_csv(out/"supervised_model_comparison.csv",index=False)
    best_name=str(results.iloc[0]["model"])
    best_pipe=fitted[best_name]
    # Three-fold macro-F1 validation on a separate training-only subset.
    cv_n=min(30000,len(X_cmp))
    if cv_n < len(X_cmp):
        X_cv,_,y_cv,_=train_test_split(X_cmp,y_cmp,train_size=cv_n,random_state=SEED+1,stratify=y_cmp)
    else:
        X_cv,y_cv=X_cmp,y_cmp
    cv_scores=[]
    splitter=StratifiedKFold(3,shuffle=True,random_state=SEED)
    for cv_train_idx,cv_valid_idx in splitter.split(X_cv,y_cv):
        cv_model=clone(best_pipe)
        y_fold=y_cv.iloc[cv_train_idx]
        if best_name=="XGBoost":
            # Convert target labels for XGBoost, then restore them for metric calculation.
            cv_model.fit(X_cv.iloc[cv_train_idx],y_fold.to_numpy()-1,
                model__sample_weight=compute_sample_weight("balanced",y_fold))
            cv_pred=cv_model.predict(X_cv.iloc[cv_valid_idx])+1
        else:
            cv_model.fit(X_cv.iloc[cv_train_idx],y_fold)
            cv_pred=cv_model.predict(X_cv.iloc[cv_valid_idx])
        cv_scores.append(f1_score(y_cv.iloc[cv_valid_idx],cv_pred,average="macro",zero_division=0))
    cv_scores=np.asarray(cv_scores,dtype=float)
    # Fit on the training partition first so the held-out test metrics remain valid.
    final=best_pipe
    t=time.time()
    if best_name=="XGBoost":
        # Keep the application-facing severity classes as 1–4 after XGBoost prediction.
        final.fit(X_train_full,y_train_full.to_numpy()-1,model__sample_weight=compute_sample_weight("balanced",y_train_full))
    else:
        final.fit(X_train_full,y_train_full)
    fit_seconds=time.time()-t
    pred=final.predict(X_test)
    if best_name=="XGBoost": pred=pred+1
    probs=final.predict_proba(X_test)
    final_metrics=metrics(y_test,pred,fit_seconds)
    try:
        auc_target=y_test.to_numpy()-1 if best_name=="XGBoost" else y_test.to_numpy()
        final_metrics["roc_auc_ovr_macro"]=float(roc_auc_score(auc_target,probs,labels=[0,1,2,3] if best_name=="XGBoost" else [1,2,3,4],multi_class="ovr",average="macro"))
    except Exception as exc:
        final_metrics["roc_auc_ovr_macro"]=None
        final_metrics["roc_auc_note"]=str(exc)
    final_metrics["selected_model"]=best_name
    final_metrics["test_records"]=len(y_test)
    final_metrics["train_records"]=len(y_train_full)
    final_metrics["evaluation_train_records"]=len(y_train_full)
    final_metrics["validation_records"]=len(y_val)
    final_metrics["comparison_records"]=len(y_cmp)
    final_metrics["deployment_fit_scope"]="training_partition"
    final_metrics["selection_partition"]="validation (test set held out until final evaluation)"
    final_metrics["classification_report"]=classification_report(y_test,pred,output_dict=True,zero_division=0)
    final_metrics["confusion_matrix"]=confusion_matrix(y_test,pred,labels=[1,2,3,4]).tolist()
    final_metrics["hyperparameter_search"]=lgbm_search
    final_metrics["selected_model_cross_validation"]={"fold_macro_f1":[float(v) for v in cv_scores],
      "mean_macro_f1":float(np.mean(cv_scores)),"std_macro_f1":float(np.std(cv_scores)),
      "validation_rows":int(cv_n),"folds":3}
    final_metrics["test_probability_row_sum_min"]=float(probs.sum(axis=1).min())
    final_metrics["test_probability_row_sum_max"]=float(probs.sum(axis=1).max())
    if a.refit_all_rows:
        del X_train_full,X_test,y_train_full,y_test,X_fit,X_val,y_fit,y_val,X_cmp,y_cmp,X_cv,y_cv
        del cv_scores,fitted,best_pipe,pred,probs
        gc.collect()
        raw_all,y_all=load_dataset(a.input)
        X_all=engineer_features(raw_all)
        del raw_all
        gc.collect()
        t=time.time()
        if best_name=="XGBoost":
            # Refit on every valid input row only after the untouched test metrics are saved.
            final.fit(X_all,y_all.to_numpy()-1,
                model__sample_weight=compute_sample_weight("balanced",y_all))
        else:
            final.fit(X_all,y_all)
        final_metrics["deployment_fit_records"]=len(y_all)
        final_metrics["deployment_fit_scope"]="all_valid_input_rows"
        final_metrics["deployment_fit_note"]="Holdout metrics were computed before this deployment refit."
        final_metrics["deployment_fit_seconds"]=float(time.time()-t)
        del X_all,y_all
        gc.collect()
    joblib.dump(final,model_dir/"severity_pipeline.joblib")
    (out/"final_model_metrics.json").write_text(json.dumps(final_metrics,indent=2))
    results.to_json(out/"model_comparison.json",orient="records",indent=2)
    print("FINAL",json.dumps({k:v for k,v in final_metrics.items() if k not in ["classification_report","confusion_matrix"]},indent=2))
if __name__=="__main__": main()
