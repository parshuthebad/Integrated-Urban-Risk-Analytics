"""Loads persisted models lazily; never fabricates predictions when artifacts are absent."""
from pathlib import Path
import joblib,pandas as pd
from ml.common import engineer_features

class InferenceService:
    """Load available model artifacts and return explicit, warning-aware assessments."""

    def __init__(self,model_dir="models"):
        """Load the supervised and clustering pipelines from the configured directory."""
        self.model_dir=Path(model_dir); self.supervised=None; self.cluster=None
        sp=self.model_dir/"supervised/severity_pipeline.joblib"
        cp=self.model_dir/"clustering/cluster_assignment.joblib"
        if sp.exists(): self.supervised=joblib.load(sp)
        if cp.exists(): self.cluster=joblib.load(cp)

    def assess(self,model_inputs):
        """Predict reported severity and cluster membership from one incident's inputs."""
        row=pd.DataFrame([model_inputs])
        from ml.common import FEATURES,BOOLEAN
        derived={"Hour","Month","Weekday","Is_Weekend","Is_Rush_Hour","Is_Night"}
        missing=[]
        for name in FEATURES:
            if name in derived and model_inputs.get("Start_Time"): continue
            value=model_inputs.get(name)
            if value is None or (isinstance(value,float) and pd.isna(value)): missing.append(name)
        if not model_inputs.get("Start_Time"): missing.append("Start_Time")
        elif pd.isna(pd.to_datetime(model_inputs.get("Start_Time"),errors="coerce",format="mixed")):
            missing.append("Start_Time (invalid timestamp)")
        result={"severity":None,"probabilities":None,"cluster_id":None,"cluster_distance":None,
                "cluster_profile":None,"historical_profile_score":None,"warnings":[]}
        if missing:
            result["warnings"].append(f"{len(missing)} model input field(s) missing; fitted preprocessing will impute them: {', '.join(missing[:12])}")
        if self.supervised is not None:
            features=engineer_features(row)
            model=self.supervised
            pred=int(model.predict(features)[0])
            classes=model.named_steps["model"].classes_
            if model.named_steps["model"].__class__.__name__=="XGBClassifier":
                pred+=1; classes=classes+1
            result["severity"]=pred
            probs=model.predict_proba(features)[0]
            result["probabilities"]={str(int(c)):float(p) for c,p in zip(classes,probs)}
        else: result["warnings"].append("Severity model artifact not found; run ml/train_supervised.py.")
        if self.cluster is not None:
            features=engineer_features(row)
            z=self.cluster["preprocessor"].transform(features)
            if hasattr(z,"toarray"): z=z.toarray()
            import numpy as np
            z=np.asarray(z,dtype=np.float32)
            model=self.cluster["model"]
            dist=float(model.transform(z).min(axis=1)[0])
            result["cluster_distance"]=dist
            if dist>self.cluster["distance_threshold_99pct"]:
                result["warnings"].append("Incident is outside the 99th-percentile training centroid-distance threshold; no cluster assignment returned.")
            else:
                result["cluster_id"]=int(model.predict(z)[0])
                profile=self.cluster.get("cluster_profiles",{}).get(str(result["cluster_id"]),{})
                result["cluster_profile"]=profile.get("name")
                result["historical_profile_score"]=profile.get("risk_context_score")
        else: result["warnings"].append("Cluster model artifact not found; run ml/train_clustering.py.")
        return result
