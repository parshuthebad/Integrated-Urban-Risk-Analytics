"""Compare clustering algorithms on a shared evaluation sample; fit K-Means for online assignment."""
from __future__ import annotations
import argparse,json,time
from pathlib import Path
import numpy as np,pandas as pd,joblib
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import RobustScaler,OneHotEncoder
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.cluster import KMeans,AgglomerativeClustering,DBSCAN
from sklearn.metrics import silhouette_score,davies_bouldin_score,calinski_harabasz_score,adjusted_rand_score
from sklearn.model_selection import train_test_split
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ml.common import load_dataset,engineer_features,NUMERIC,CATEGORICAL,BOOLEAN,QuantileClipper

SEED=42
def build_transformer():
    """Prepare numeric, categorical, and Boolean features for clustering."""
    num=Pipeline([("clip",QuantileClipper(.01,.99)),("imputer",SimpleImputer(strategy="median",add_indicator=True)),("scale",RobustScaler(quantile_range=(25,75)))])
    cat=Pipeline([("imputer",SimpleImputer(strategy="most_frequent")),("onehot",OneHotEncoder(handle_unknown="ignore",min_frequency=100))])
    bool_pipe=Pipeline([("imputer",SimpleImputer(strategy="most_frequent"))])
    return ColumnTransformer([("num",num,NUMERIC),("cat",cat,CATEGORICAL),("bool",bool_pipe,BOOLEAN)])

def score_clusters(z,labels):
    """Compute clustering-quality metrics for non-noise labels."""
    labels=np.asarray(labels); keep=labels!=-1; unique=np.unique(labels[keep])
    out={"clusters_excluding_noise":int(len(unique)),"noise_percentage":float((~keep).mean()*100)}
    if len(unique)<2 or keep.sum()<20:
        out.update({"silhouette":None,"davies_bouldin":None,"calinski_harabasz":None}); return out
    zz=z[keep]; ll=labels[keep]
    out["silhouette"]=float(silhouette_score(zz,ll))
    out["davies_bouldin"]=float(davies_bouldin_score(zz,ll))
    out["calinski_harabasz"]=float(calinski_harabasz_score(zz,ll))
    return out

def profile_name(group,global_means,global_stds,mean_sev):
    """Create a concise, data-derived label for a cluster profile."""
    feature_labels={
      "Temperature(F)":("Warmer","Cooler"),"Humidity(%)":("More humid","Drier"),
      "Visibility(mi)":("Clearer visibility","Reduced visibility"),"Wind_Speed(mph)":("Windier","Less windy"),
      "Precipitation(in)":("Wetter","Drier precipitation profile"),"Hour":("Later-day","Earlier-day"),
      "Month":("Later-year","Earlier-year"),"Start_Lat":("Northern","Southern"),
      "Start_Lng":("Eastern","Western")}
    contrasts=[]
    for col,(positive,negative) in feature_labels.items():
        if col not in group or col not in global_means: continue
        val=group[col].mean()
        if pd.isna(val) or global_stds[col]==0: continue
        z=(val-global_means[col])/global_stds[col]
        if abs(z)>.25: contrasts.append((abs(z),positive if z>0 else negative))
    descriptors=[x[1] for x in sorted(contrasts,reverse=True)[:2]]
    traffic=("lower" if mean_sev<2.0 else "moderate" if mean_sev<2.6 else "higher")
    return (" · ".join(descriptors) if descriptors else "Mixed environmental pattern")+f" · {traffic} reported impact"

def main():
    """Compare clustering methods and save the selected K-Means artifact."""
    ap=argparse.ArgumentParser()
    ap.add_argument("--input",default="data/raw/US_Accidents_March23_sampled_500k.csv")
    ap.add_argument("--sample-rows",type=int,default=50000)
    ap.add_argument("--output-dir",default="reports/clustering")
    ap.add_argument("--model-dir",default="models/clustering")
    a=ap.parse_args()
    out=Path(a.output_dir); out.mkdir(parents=True,exist_ok=True)
    md=Path(a.model_dir); md.mkdir(parents=True,exist_ok=True)
    raw,y=load_dataset(a.input); X=engineer_features(raw)
    if len(X)>a.sample_rows: Xs,_,ys,_=train_test_split(X,y,train_size=a.sample_rows,random_state=SEED,stratify=y)
    else: Xs=X; ys=y
    prep=build_transformer(); t=time.time(); z=prep.fit_transform(Xs)
    if hasattr(z,"toarray"): z=z.toarray()
    z=np.asarray(z,dtype=np.float32); prep_time=time.time()-t
    # All algorithm metrics use the same fixed evaluation sample.
    rng=np.random.default_rng(SEED); eval_n=min(8000,len(z)); ei=np.sort(rng.choice(len(z),eval_n,replace=False)); ze=z[ei]
    rows=[]; best_k=None; best_s=-2
    for k in range(2,9):
        model=KMeans(n_clusters=k,n_init=10,random_state=SEED)
        t=time.time(); model.fit(z); labels=model.predict(ze); elapsed=time.time()-t
        metrics=score_clusters(ze,labels)
        rows.append({"algorithm":"KMeans","parameters":{"n_clusters":k,"evaluation_rows":eval_n},
                     "fit_seconds":elapsed,**metrics})
        if metrics["silhouette"] is not None and metrics["silhouette"]>best_s:
            best_s=metrics["silhouette"]; best_k=k
    # Agglomerative on the same evaluation sample (quadratic cost).
    for k in [3,5,7]:
        model=AgglomerativeClustering(n_clusters=k,linkage="ward")
        t=time.time(); labels=model.fit_predict(ze); elapsed=time.time()-t
        rows.append({"algorithm":"Agglomerative","parameters":{"n_clusters":k,"linkage":"ward","evaluation_rows":eval_n},
                     "fit_seconds":elapsed,**score_clusters(ze,labels)})
    # DBSCAN on exactly the same evaluation sample; noise (-1) excluded from indices.
    for eps in [1.5,2.0,2.5,3.0,3.5]:
        model=DBSCAN(eps=eps,min_samples=15,n_jobs=-1)
        t=time.time(); labels=model.fit_predict(ze); elapsed=time.time()-t
        rows.append({"algorithm":"DBSCAN","parameters":{"eps":eps,"min_samples":15,"evaluation_rows":eval_n},
                     "fit_seconds":elapsed,**score_clusters(ze,labels)})
    # KMeans is retained for scalable predict(); stability is assessed over random seeds.
    km=KMeans(n_clusters=best_k or 5,n_init=20,random_state=SEED)
    t=time.time(); km.fit(z); km_time=time.time()-t
    stability_labels=[]
    for seed in [42,43,44]:
        model=KMeans(n_clusters=km.n_clusters,n_init=10,random_state=seed).fit(z)
        stability_labels.append(model.predict(ze))
    stability=[]
    for i in range(len(stability_labels)):
        for j in range(i+1,len(stability_labels)):
            stability.append(float(adjusted_rand_score(stability_labels[i],stability_labels[j])))
    dist=km.transform(z).min(axis=1)
    profile_frame=Xs.iloc[ei].copy()
    profile_frame["cluster"]=km.predict(ze)
    profile_frame["severity_for_interpretation"]=ys.iloc[ei].to_numpy()
    global_means={c:float(Xs[c].mean()) for c in ["Temperature(F)","Humidity(%)","Visibility(mi)","Wind_Speed(mph)","Precipitation(in)","Hour","Month","Start_Lat","Start_Lng"]}
    global_stds={c:float(Xs[c].std() or 1) for c in global_means}
    profiles={}
    for cid,group in profile_frame.groupby("cluster"):
        mean_sev=float(group["severity_for_interpretation"].mean())
        profiles[str(int(cid))]={"name":profile_name(group,global_means,global_stds,mean_sev),
          "records_in_evaluation_sample":int(len(group)),"mean_severity":mean_sev,
          "risk_context_score":(mean_sev-1)/3*100,
          "mean_latitude":float(group["Start_Lat"].mean()),
          "mean_longitude":float(group["Start_Lng"].mean()),
          "mean_temperature_f":float(group["Temperature(F)"].mean()),
          "mean_humidity":float(group["Humidity(%)"].mean()),
          "top_weather":str(group["Weather_Condition"].mode().iloc[0]) if group["Weather_Condition"].notna().any() else "Unknown"}
    final={"algorithm":"KMeans","n_clusters":int(km.n_clusters),"preprocessor":prep,"model":km,
      "cluster_profiles":profiles,"feature_columns":NUMERIC+CATEGORICAL+BOOLEAN,"sample_rows":len(Xs),
      "assignment_method":"Saved preprocessor plus KMeans.predict; incidents beyond the 99th-percentile nearest-centroid distance are unassigned.",
      "distance_threshold_99pct":float(np.quantile(dist,.99))}
    joblib.dump(final,md/"cluster_assignment.joblib")
    pd.DataFrame([{"cluster":k,**v} for k,v in profiles.items()]).to_csv(out/"kmeans_cluster_profiles.csv",index=False)
    pd.DataFrame([{"cluster":int(c),"records":int(v)} for c,v in pd.Series(km.predict(ze)).value_counts().items()]).to_csv(out/"kmeans_cluster_sizes.csv",index=False)
    result={"selected_algorithm":"KMeans","selected_k":int(km.n_clusters),"sample_rows":len(Xs),
      "evaluation_rows_per_algorithm":eval_n,"preprocessing_seconds":prep_time,"final_fit_seconds":km_time,
      "stability":{"seeds":[42,43,44],"mean_pairwise_adjusted_rand_index":float(np.mean(stability)),"pairwise_ari":stability},
      "metrics":rows,"selection_note":"KMeans chosen as the deployable assignment model; algorithm metrics were calculated on the same evaluation rows. Agglomerative and DBSCAN are comparison methods; DBSCAN noise is excluded from internal indices."}
    (out/"clustering_comparison.json").write_text(json.dumps(result,indent=2))
    pd.DataFrame([{"algorithm":r["algorithm"],"parameters":json.dumps(r["parameters"]),
      "silhouette":r["silhouette"],"davies_bouldin":r["davies_bouldin"],
      "calinski_harabasz":r["calinski_harabasz"],"noise_percentage":r["noise_percentage"],
      "fit_seconds":r["fit_seconds"]} for r in rows]).to_csv(out/"clustering_comparison.csv",index=False)
    print(json.dumps({"selected_algorithm":"KMeans","k":km.n_clusters,"stability":result["stability"],"metrics":rows},indent=2))
if __name__=="__main__": main()
