"""Tests for persisted model inference, input warnings, priority scoring, and data loading."""
import pandas as pd
from backend.services.inference import InferenceService
from backend.services.priority import calculate_priority,DEFAULT_WEIGHTS
from ml.common import load_dataset

SAMPLE={
 "Start_Time":"2023-03-15 08:30:00","Start_Lat":34.05,"Start_Lng":-118.24,"State":"CA",
 "Temperature(F)":65,"Humidity(%)":60,"Pressure(in)":29.9,"Visibility(mi)":10,
 "Wind_Speed(mph)":5,"Precipitation(in)":0,"Wind_Chill(F)":64,
 "Weather_Condition":"Clear","Wind_Direction":"W","Sunrise_Sunset":"Day",
 "Traffic_Signal":True,"Crossing":False,"Junction":False,"Amenity":False,
 "Bump":False,"Give_Way":False,"No_Exit":False,"Railway":False,"Roundabout":False,
 "Station":False,"Stop":False,"Traffic_Calming":False,"Turning_Loop":False
}

def test_saved_models_return_supported_predictions():
    """Check both persisted models return supported outputs for a complete input."""
    service=InferenceService("models")
    assert service.supervised is not None
    assert service.cluster is not None
    result=service.assess(SAMPLE)
    assert result["severity"] in [1,2,3,4]
    assert set(result["probabilities"])=={"1","2","3","4"}
    assert abs(sum(result["probabilities"].values())-1)<1e-5
    assert result["cluster_id"] in [0,1]
    assert result["cluster_profile"]

def test_missing_inputs_are_reported_not_silently_hidden():
    """Ensure model inference reports missing features rather than concealing them."""
    service=InferenceService("models")
    result=service.assess({"Start_Time":"2023-03-15 08:30:00","Start_Lat":34.05,"Start_Lng":-118.24})
    assert result["severity"] in [1,2,3,4]
    assert any("missing" in x.lower() for x in result["warnings"])

def test_priority_components_and_weights_are_transparent():
    """Verify active score contributions sum to the score and disclose missing inputs."""
    result=calculate_priority({"severity":100,"traffic_disruption":50,"geographical_context":None})
    assert 0<=result["score"]<=100
    assert "geographical_context" in result["missing_components"]
    assert abs(sum(result["contributions"].values())-result["score"])<.02

def test_dataset_loader_keeps_model_columns_and_filters_invalid_targets(tmp_path):
    """Keep only valid severity rows and exclude unused source columns."""
    source=tmp_path/"accidents.csv"
    pd.DataFrame({
        "Severity":[1,2,5,None],
        "Start_Time":["2022-01-01 08:00:00"]*4,
        "State":["CA","TX","NY","WA"],
        "Description":["unused"]*4
    }).to_csv(source,index=False)

    raw,target=load_dataset(str(source))

    assert len(target)==2
    assert target.tolist()==[1,2]
    assert "Description" not in raw.columns
    assert {"Severity","Start_Time","State"}.issubset(raw.columns)
