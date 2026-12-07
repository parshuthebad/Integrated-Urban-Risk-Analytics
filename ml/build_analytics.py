"""Build dashboard-ready historical summaries and a grid-based geographic context index."""
import argparse,json,math
from pathlib import Path
from collections import Counter
import pandas as pd
def main():
    """Build the aggregates and geographic context files consumed by the dashboard."""
    ap=argparse.ArgumentParser()
    ap.add_argument("--input",default="data/raw/US_Accidents_March23_sampled_500k.csv")
    ap.add_argument("--output-dir",default="reports/eda")
    ap.add_argument("--grid-size",type=float,default=.05)
    a=ap.parse_args(); out=Path(a.output_dir); out.mkdir(parents=True,exist_ok=True)
    sev=Counter(); years=Counter(); months=Counter(); hours=Counter(); states=Counter(); weather=Counter(); cells=Counter()
    total=0; chunks=0
    for df in pd.read_csv(a.input,chunksize=50000,low_memory=False):
        chunks+=1; total+=len(df)
        sev.update(df["Severity"].value_counts().to_dict())
        ts=pd.to_datetime(df["Start_Time"],errors="coerce",format="mixed")
        years.update(ts.dt.year.dropna().astype(int).astype(str).value_counts().to_dict())
        months.update(ts.dt.to_period("M").dropna().astype(str).value_counts().to_dict())
        hours.update(ts.dt.hour.dropna().astype(int).astype(str).value_counts().to_dict())
        states.update(df["State"].value_counts().to_dict())
        weather.update(df["Weather_Condition"].dropna().value_counts().to_dict())
        lat=pd.to_numeric(df["Start_Lat"],errors="coerce")
        lng=pd.to_numeric(df["Start_Lng"],errors="coerce")
        latbin=(lat/a.grid_size).apply(math.floor)*a.grid_size
        lngbin=(lng/a.grid_size).apply(math.floor)*a.grid_size
        pairs=pd.DataFrame({"lat":latbin,"lng":lngbin}).dropna()
        cells.update((f"{x:.2f}|{y:.2f}" for x,y in pairs.itertuples(index=False,name=None)))
    sorted_cells=cells.most_common()
    counts=[v for _,v in sorted_cells]
    p99=float(pd.Series(counts).quantile(.99)) if counts else 1
    geo={key:{"count":int(count),"score":round(min(100,count/max(p99,1)*100),2)} for key,count in sorted_cells}
    hotspots=[]
    for key,count in sorted_cells[:500]:
        la,lo=map(float,key.split("|"))
        hotspots.append({"latitude":la+a.grid_size/2,"longitude":lo+a.grid_size/2,"records":int(count),
                         "risk_score":geo[key]["score"]})
    result={"records":total,"severity_distribution":{str(k):int(v) for k,v in sorted(sev.items())},
      "accidents_by_year":{k:int(v) for k,v in sorted(years.items())},
      "accidents_by_month":{k:int(v) for k,v in sorted(months.items())},
      "accidents_by_hour":{k:int(v) for k,v in sorted(hours.items(),key=lambda kv:int(kv[0]))},
      "top_states":[{"state":k,"records":int(v)} for k,v in states.most_common(20)],
      "top_weather":[{"weather":k,"records":int(v)} for k,v in weather.most_common(20)],
      "hotspots":hotspots,"grid_size_degrees":a.grid_size,"chunks_processed":chunks}
    (out/"analytics.json").write_text(json.dumps(result,indent=2))
    (out/"geo_grid.json").write_text(json.dumps({"grid_size_degrees":a.grid_size,"cells":geo},separators=(",",":")))
    print(f"Built summaries for {total:,} records and {len(cells):,} geographic grid cells.")
if __name__=="__main__": main()
