"""Recreate a compact, chunked dataset audit without loading the full CSV at once."""
import argparse, json
from collections import Counter
from pathlib import Path
import pandas as pd

def main():
    """Audit the input dataset's schema, targets, coverage, and data quality."""
    ap=argparse.ArgumentParser()
    ap.add_argument("--input",default="data/raw/US_Accidents_March23_sampled_500k.csv")
    ap.add_argument("--output",default="reports/eda/dataset_audit_runtime.json")
    ap.add_argument("--chunksize",type=int,default=50000)
    a=ap.parse_args()
    path=Path(a.input)
    if not path.exists(): raise FileNotFoundError(f"Place the dataset at {path}")
    header=pd.read_csv(path,nrows=0)
    total=0; missing=pd.Series(0,index=header.columns,dtype="int64"); severity=Counter()
    ids=set(); duplicate_ids=0
    for chunk in pd.read_csv(path,chunksize=a.chunksize,low_memory=False):
        total+=len(chunk); missing+=chunk.isna().sum()
        severity.update(chunk["Severity"].value_counts().to_dict())
        for value in chunk["ID"].dropna().astype(str):
            if value in ids: duplicate_ids+=1
            else: ids.add(value)
    result={"file":path.name,"bytes":path.stat().st_size,"rows":total,"columns":len(header.columns),
            "column_names":header.columns.tolist(),"missing_counts":missing.astype(int).to_dict(),
            "missing_percent":(missing/total*100).round(3).to_dict(),
            "severity_counts":{str(k):int(v) for k,v in severity.items()},
            "duplicate_ids":duplicate_ids}
    out=Path(a.output); out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(result,indent=2)); print(json.dumps(result,indent=2))
if __name__=="__main__": main()
