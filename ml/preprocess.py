"""Create a reproducible feature-only training table from the supplied CSV."""
import argparse
from pathlib import Path
import pandas as pd
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ml.common import load_dataset,engineer_features

def main():
    """Create the processed feature dataset used by offline analytics workflows."""
    ap=argparse.ArgumentParser()
    ap.add_argument("--input",default="data/raw/US_Accidents_March23_sampled_500k.csv")
    ap.add_argument("--output",default="data/processed/model_features.csv")
    a=ap.parse_args()
    raw,y=load_dataset(a.input)
    X=engineer_features(raw)
    result=X.copy(); result.insert(0,"Severity",y.to_numpy())
    out=Path(a.output); out.parent.mkdir(parents=True,exist_ok=True)
    result.to_csv(out,index=False)
    print(f"Saved {len(result):,} rows and {len(result.columns)} columns to {out}")
if __name__=="__main__": main()
