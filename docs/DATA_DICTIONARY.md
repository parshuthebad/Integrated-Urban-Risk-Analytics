# US Accidents (2016–2023) Data Dictionary

The following descriptions summarize the 46 columns in the uploaded CSV. `Severity` is the reported traffic-impact target (1–4), not a bodily-injury or fatality field.

| Column | Detected type | Meaning / project treatment |
|---|---|---|
| `ID` | object | Unique accident record identifier; excluded from modelling. |
| `Source` | object | Reporting source label; retained for audit only, excluded from the initial model. |
| `Severity` | int64 | Ordinal reported traffic-impact severity, 1 (lowest) to 4 (highest); supervised target only. |
| `Start_Time` | object | Reported incident start timestamp; derive hour, month, weekday, weekend, rush-hour and night features. |
| `End_Time` | object | Time when reported traffic impact ended; post-event information, excluded from initial inference. |
| `Start_Lat` | float64 | Latitude of reported incident start; candidate feature and map coordinate. |
| `Start_Lng` | float64 | Longitude of reported incident start; candidate feature and map coordinate. |
| `End_Lat` | float64 | Latitude of reported incident end; 44.08% missing; excluded from initial inference. |
| `End_Lng` | float64 | Longitude of reported incident end; 44.08% missing; excluded from initial inference. |
| `Distance(mi)` | float64 | Reported affected road-segment length in miles; excluded from initial inference due to potential post-event leakage. |
| `Description` | object | Free-text incident description; excluded initially because it may contain outcome clues. |
| `Street` | object | Street associated with the record; descriptive/geographic context. |
| `City` | object | City associated with the record; descriptive/geographic context. |
| `County` | object | County associated with the record; descriptive/geographic context. |
| `State` | object | US state code; used as a categorical model feature, with geographic-generalization caveats. |
| `Zipcode` | object | Postal code; high-cardinality location descriptor, excluded from initial model. |
| `Country` | object | Country label; one value in this sample. |
| `Timezone` | object | Time-zone label associated with the location. |
| `Airport_Code` | object | Associated weather-station/airport code; excluded initially. |
| `Weather_Timestamp` | object | Timestamp of weather observation; must be no later than incident start to be eligible for operational inference. |
| `Temperature(F)` | float64 | Temperature in Fahrenheit. |
| `Wind_Chill(F)` | float64 | Wind chill in Fahrenheit. |
| `Humidity(%)` | float64 | Relative humidity percentage. |
| `Pressure(in)` | float64 | Atmospheric pressure in inches of mercury. |
| `Visibility(mi)` | float64 | Visibility in miles. |
| `Wind_Direction` | object | Reported wind direction category. |
| `Wind_Speed(mph)` | float64 | Wind speed in miles per hour. |
| `Precipitation(in)` | float64 | Precipitation amount in inches. |
| `Weather_Condition` | object | Text weather-condition category. |
| `Amenity` | bool | Indicator for an amenity-related road feature. |
| `Bump` | bool | Indicator for a road bump. |
| `Crossing` | bool | Indicator for a crossing. |
| `Give_Way` | bool | Indicator for a give-way feature. |
| `Junction` | bool | Indicator for a junction. |
| `No_Exit` | bool | Indicator for a no-exit feature. |
| `Railway` | bool | Indicator for a railway crossing/feature. |
| `Roundabout` | bool | Indicator for a roundabout. |
| `Station` | bool | Indicator for a station. |
| `Stop` | bool | Indicator for a stop sign/feature. |
| `Traffic_Calming` | bool | Indicator for traffic-calming infrastructure. |
| `Traffic_Signal` | bool | Indicator for a traffic signal. |
| `Turning_Loop` | bool | Indicator for a turning loop. |
| `Sunrise_Sunset` | object | Day/night indicator based on sunrise/sunset. |
| `Civil_Twilight` | object | Civil twilight day/night indicator. |
| `Nautical_Twilight` | object | Nautical twilight day/night indicator. |
| `Astronomical_Twilight` | object | Astronomical twilight day/night indicator. |

## Modelling feature set used

The initial supervised and clustering pipelines use incident start coordinates, selected weather variables, state, weather condition, wind direction, sunrise/sunset, the 13 Boolean road indicators, and engineered time features. The supervised target is excluded from clustering inputs. End-time, end-coordinate, distance, identifier and free-text fields are excluded from initial online inference.

Missingness is handled by fitted training preprocessors. Operators are shown missing-input warnings. Model imputation is not presented as observed information.
