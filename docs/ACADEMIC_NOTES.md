# Academic Interpretation Notes

- The supervised target is the dataset's reported traffic-impact Severity (1–4), not bodily-injury severity.
- Class imbalance is substantial; report per-class precision/recall/F1, macro F1 and balanced accuracy.
- Association and model attribution are not causal explanations.
- A random stratified split measures interpolation within the sampled data. A chronological evaluation is also desirable, but severity coding/reporting practices may vary over time.
- Geographic hotspot density describes recorded historical incident concentration, not a causal hazard or future probability.
- K-Means, Agglomerative and DBSCAN optimize different structures; internal indices are not interchangeable and can be misleading for non-convex or density-varying clusters.
- DBSCAN noise is not an ordinary cluster and is excluded from cluster-only internal metrics.
- Resource priority is a configurable rule-based score, not a learned probability or scientifically validated harm estimate.
