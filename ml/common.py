"""Shared, leakage-conscious feature engineering for US Accidents."""
from __future__ import annotations
import pandas as pd
import numpy as np
from sklearn.base import BaseEstimator, TransformerMixin

TARGET = "Severity"
NUMERIC = [
    "Start_Lat", "Start_Lng", "Temperature(F)", "Humidity(%)",
    "Pressure(in)", "Visibility(mi)", "Wind_Speed(mph)", "Precipitation(in)",
    "Wind_Chill(F)", "Hour", "Month", "Weekday", "Is_Weekend", "Is_Rush_Hour",
    "Is_Night",
]
CATEGORICAL = ["State", "Weather_Condition", "Wind_Direction", "Sunrise_Sunset"]
BOOLEAN = [
    "Amenity", "Bump", "Crossing", "Give_Way", "Junction", "No_Exit",
    "Railway", "Roundabout", "Station", "Stop", "Traffic_Calming",
    "Traffic_Signal", "Turning_Loop",
]
FEATURES = NUMERIC + CATEGORICAL + BOOLEAN

def engineer_features(frame: pd.DataFrame) -> pd.DataFrame:
    """Create only features that can be derived from the incident start report."""
    df = frame.copy()
    if "Start_Time" in df:
        ts = pd.to_datetime(df["Start_Time"], errors="coerce", format="mixed")
        df["Hour"] = ts.dt.hour
        df["Month"] = ts.dt.month
        df["Weekday"] = ts.dt.dayofweek
        df["Is_Weekend"] = ts.dt.dayofweek.isin([5, 6]).astype("float")
        df["Is_Rush_Hour"] = ts.dt.hour.isin([7, 8, 9, 16, 17, 18]).astype("float")
        df["Is_Night"] = ((ts.dt.hour < 6) | (ts.dt.hour >= 20)).astype("float")
    # Normalize source Boolean indicators to numeric 0/1 while preserving nulls.
    for c in BOOLEAN:
        if c in df:
            df[c] = df[c].astype("float")
    for c in FEATURES:
        if c not in df:
            df[c] = np.nan
    return df[FEATURES]

def load_dataset(path: str):
    """Load only model features and keep rows with a supported severity target."""
    needed_columns = set(FEATURES) | {TARGET, "Start_Time"}
    df = pd.read_csv(path, usecols=lambda column: column in needed_columns, low_memory=False)
    if TARGET not in df:
        raise ValueError("Dataset must contain documented Severity target; no substitute target will be invented.")
    y = pd.to_numeric(df[TARGET], errors="coerce")
    valid = y.isin([1, 2, 3, 4])
    df = df.loc[valid].copy()
    y = y.loc[valid].astype(int)
    if y.empty:
        raise ValueError("Severity exists but contains no valid classes 1, 2, 3, 4.")
    return df, y


class QuantileClipper(BaseEstimator, TransformerMixin):
    """Winsorize numeric columns at training-only quantiles; never drops observations."""
    def __init__(self, lower=0.01, upper=0.99):
        """Store the lower and upper quantiles used to cap numeric features."""
        self.lower=lower; self.upper=upper
    def fit(self, X, y=None):
        """Learn clipping bounds from the current training partition."""
        values=np.asarray(X,dtype=float)
        self.lower_bounds_=np.nanquantile(values,self.lower,axis=0)
        self.upper_bounds_=np.nanquantile(values,self.upper,axis=0)
        return self
    def transform(self, X):
        """Clip each feature to the quantiles learned during fitting."""
        values=np.asarray(X,dtype=float)
        return np.clip(values,self.lower_bounds_,self.upper_bounds_)
