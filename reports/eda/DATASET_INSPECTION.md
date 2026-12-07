# Dataset Inspection Report

## 1. Source file and scope

- File: `US_Accidents_March23_sampled_500k.csv`
- Size: 197,199,338 bytes (188.1 MiB)
- Encoding: UTF-8 compatible; delimiter: comma
- Records: 500,000
- Columns: 46
- This is a sampled 500,000-record extract. The sampling procedure is not documented inside the CSV.
- The original CSV is intentionally excluded from the distributable project ZIP.

## 2. Target variable

`Severity` exists, has no missing values, and contains integer classes 1–4. It is treated as an ordinal reported traffic-impact severity label, not as a verified injury/fatality label.

| Severity | Records | Percentage |
|---:|---:|---:|
| 1 | 4,274 | 0.85% |
| 2 | 398,142 | 79.63% |
| 3 | 84,520 | 16.90% |
| 4 | 13,064 | 2.61% |

Class imbalance is substantial. Model selection must emphasize macro F1, balanced accuracy, class-wise recall, and generalization rather than accuracy alone.

## 3. Missing values

| Column | Missing | Percentage |
|---|---:|---:|
| `End_Lng` | 220,377 | 44.08% |
| `End_Lat` | 220,377 | 44.08% |
| `Precipitation(in)` | 142,616 | 28.52% |
| `Wind_Chill(F)` | 129,017 | 25.80% |
| `Wind_Speed(mph)` | 36,987 | 7.40% |
| `Visibility(mi)` | 11,291 | 2.26% |
| `Wind_Direction` | 11,197 | 2.24% |
| `Humidity(%)` | 11,130 | 2.23% |
| `Weather_Condition` | 11,101 | 2.22% |
| `Temperature(F)` | 10,466 | 2.09% |
| `Pressure(in)` | 8,928 | 1.79% |
| `Weather_Timestamp` | 7,674 | 1.53% |
| `Sunrise_Sunset` | 1,483 | 0.30% |
| `Civil_Twilight` | 1,483 | 0.30% |
| `Astronomical_Twilight` | 1,483 | 0.30% |
| `Nautical_Twilight` | 1,483 | 0.30% |
| `Airport_Code` | 1,446 | 0.29% |
| `Street` | 691 | 0.14% |
| `Timezone` | 507 | 0.10% |
| `Zipcode` | 116 | 0.02% |
| `Description` | 1 | 0.00% |
| `City` | 19 | 0.00% |

## 4. Data types

| Column | Inferred type (first 10,000 rows) |
|---|---|
| `ID` | object |
| `Source` | object |
| `Severity` | int64 |
| `Start_Time` | object |
| `End_Time` | object |
| `Start_Lat` | float64 |
| `Start_Lng` | float64 |
| `End_Lat` | float64 |
| `End_Lng` | float64 |
| `Distance(mi)` | float64 |
| `Description` | object |
| `Street` | object |
| `City` | object |
| `County` | object |
| `State` | object |
| `Zipcode` | object |
| `Country` | object |
| `Timezone` | object |
| `Airport_Code` | object |
| `Weather_Timestamp` | object |
| `Temperature(F)` | float64 |
| `Wind_Chill(F)` | float64 |
| `Humidity(%)` | float64 |
| `Pressure(in)` | float64 |
| `Visibility(mi)` | float64 |
| `Wind_Direction` | object |
| `Wind_Speed(mph)` | float64 |
| `Precipitation(in)` | float64 |
| `Weather_Condition` | object |
| `Amenity` | bool |
| `Bump` | bool |
| `Crossing` | bool |
| `Give_Way` | bool |
| `Junction` | bool |
| `No_Exit` | bool |
| `Railway` | bool |
| `Roundabout` | bool |
| `Station` | bool |
| `Stop` | bool |
| `Traffic_Calming` | bool |
| `Traffic_Signal` | bool |
| `Turning_Loop` | bool |
| `Sunrise_Sunset` | object |
| `Civil_Twilight` | object |
| `Nautical_Twilight` | object |
| `Astronomical_Twilight` | object |

## 5. Geography and time

- Distinct states: 49
- Start coordinates: latitude 24.562117 to 48.999569; longitude -124.497420 to -67.484130
- Start coordinates are populated for all records.
- Parsed Start_Time range: 2016-01-14 20:18:33+00:00 to 2023-03-31 22:46:13+00:00 (UTC-normalized for this audit)
- Weather timestamps are available for most records.
- Historical mapping is supported by start coordinates; use aggregation/hexbin or sampled markers for browser performance.

## 6. Duplicate and quality checks

- Duplicate IDs: 0
- Duplicate complete rows detected by row-hash check: 0
- Start-time parse failures using mixed-format parsing: 0
- Coordinates outside geographic numeric bounds: 0
- Humidity outside 0–100: 0
- Negative wind speed: 0
- Temperature outside -100°F to 150°F: 2
- Visibility above 100 miles: 3
- Negative precipitation: 0

Extreme but numerically parseable values (for example, wind speed 822.8 mph, temperature 207°F, and visibility 130 miles) require domain validation. Do not automatically delete them using a blanket IQR rule.

## 7. Initial feature policy

| Field group | Initial treatment | Reason |
|---|---|---|
| `Severity` | Supervised target only | Documented target candidate; never a clustering input |
| `ID` | Exclude | Identifier, not a predictive feature |
| `Start_Time` | Derive hour, weekday, month, and time features | Available at report time |
| `End_Time` | Exclude from inference | Post-event outcome/clearance information |
| `End_Lat`, `End_Lng` | Exclude from inference | Often unavailable at initial report; 44.08% missing |
| `Distance(mi)` | Exclude from inference | Affected road length may be known only after assessment and may leak impact |
| `Description` | Exclude initially | Free text may contain post-event/outcome clues; requires separate NLP audit |
| Weather fields | Retain with fitted imputation | Environmental context; validate timestamp relative to incident start |
| Road Boolean indicators | Candidate inputs | Structured road context; verify availability at reporting time |
| State/City/County | Evaluate separately | May create geographic memorization and generalization concerns |

## 8. Clustering candidates

Candidate features include start coordinates, time-derived features, weather measurements/conditions, and road-environment indicators. `Severity` must not be used as an input. Scaling and feature-group weighting require explicit justification because latitude/longitude can dominate unweighted distance.

## 9. Operational limitations

- Dataset is historical through March 2023 and is not a live traffic feed.
- It does not contain verified injuries/fatalities, DOT resource inventory, approved allocations, or intervention outcomes.
- Operator-entered disruption and accessibility observations must remain separate from ML predictions.
- The historical `Severity` field is a traffic-impact measure; resource-priority scoring must avoid treating it as a casualty probability.

## 10. Reproducibility

Machine-readable audit: `dataset_audit.json`. Counts and missingness were computed by chunked reading of the uploaded CSV. Numeric quantiles were estimated from the first 100,000 records and are explicitly labelled as a sample summary.

## 11. External dataset documentation

- Kaggle, *US Accidents (2016–2023)*: https://www.kaggle.com/datasets/sobhanmoosavi/us-accidents/metadata
- Moosavi et al., *A Countrywide Traffic Accident Dataset* (2019), and *Accident Risk Prediction based on Heterogeneous Sparse Data* (2019), cited by the dataset publisher.