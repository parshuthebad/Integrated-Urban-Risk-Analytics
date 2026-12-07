#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
source .venv/bin/activate
# Allow callers to override the default sample CSV without editing pipeline scripts.
DATASET="${1:-data/raw/US_Accidents_March23_sampled_500k.csv}"
if [ ! -f "$DATASET" ]; then echo "Dataset not found: $DATASET"; exit 1; fi
# Run data checks before generating analytics, model artifacts, explanations, and plots.
python ml/inspect_data.py --input "$DATASET"
python ml/preprocess.py --input "$DATASET"
python ml/build_analytics.py --input "$DATASET"
python ml/train_supervised.py --input "$DATASET" --compare-rows 50000
python ml/evaluate_saved_model.py --input "$DATASET"
python ml/train_clustering.py --input "$DATASET"
python ml/explainability.py --input "$DATASET"
python ml/temporal_validation.py --input "$DATASET"
python ml/generate_plots.py
