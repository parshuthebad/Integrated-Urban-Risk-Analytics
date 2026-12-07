# Viva Voce Questions and Answers

## Project overview

**1. What is the objective of this project?**  
To combine historical road-accident analytics, reported traffic-impact severity prediction, historical clustering and a transparent DOT resource-prioritization workflow for TMC operators.

**2. Who is the primary stakeholder?**  
The State Department of Transportation, with the Transportation Management Center as the operational unit.

**3. Does the system receive live traffic data?**  
The Geographic Risk & Maps page displays active incidents from the City of Austin's public feed, which is keyless and limited to Austin-Travis County. Operators still manually register incidents; the external reports are not sent to the model, priority workflow, or dispatch process. There is no nationwide feed.

**4. Does the system automatically dispatch resources?**  
No. It generates recommendations. An authorized DOT person must approve an allocation.

**5. Which dataset was used?**  
The supplied `US_Accidents_March23_sampled_500k.csv`, containing 500,000 rows and 46 columns.

## Dataset and preprocessing

**6. What is the target variable?**  
`Severity`, which represents reported traffic impact in four ordered classes. It is not a verified injury/fatality label.

**7. Why is the target imbalanced?**  
The uploaded sample contains approximately 79.63% class 2 and less than 1% class 1. This reflects the observed dataset distribution.

**8. Why is accuracy insufficient?**  
A model can predict the majority class and still perform poorly on minority classes. Macro F1, balanced accuracy and per-class recall provide additional information.

**9. How are missing values handled?**  
The training pipeline fits numeric median imputers and categorical/Boolean imputers on training data. The same fitted preprocessing is reused during inference, and missing-input warnings are shown.

**10. Why exclude End_Time?**  
It is post-event information and may not be known when the TMC first registers an incident.

**11. Why exclude End_Lat and End_Lng?**  
They are frequently missing and may not be available at initial report time.

**12. Why exclude Distance(mi)?**  
It may describe the affected road length after assessment and could leak post-event impact information.

**13. Why is Severity excluded from clustering?**  
Clustering is intended to discover patterns from environmental, temporal, geographic and road-context features without using the supervised target as an input.

## Supervised machine learning

**14. Which algorithms were compared?**  
Logistic Regression, Decision Tree, Random Forest, LightGBM, tuned LightGBM and XGBoost.

**15. Which model was selected?**  
XGBoost, selected using validation macro F1 rather than test-set performance or accuracy alone.

**16. What is XGBoost?**  
An optimized gradient-boosted decision-tree method that builds an ensemble sequentially, with later trees reducing errors made by earlier trees.

**17. What is macro F1?**  
The arithmetic mean of F1 scores across classes, giving each class equal importance regardless of its support.

**18. What is balanced accuracy?**  
The average recall across classes. It is useful when class frequencies differ significantly.

**19. Why use a validation set and a test set?**  
Validation is used to compare models and tune settings. The final test set is kept untouched until the selected pipeline is evaluated.

**20. What does the ROC-AUC value mean here?**  
The multiclass one-vs-rest macro ROC-AUC summarizes how well class scores rank positive examples above negatives across classes. It does not replace macro F1 or class-wise analysis.

**21. What is the main weakness of the final classifier?**  
Minority classes have low precision despite higher recall. The model creates false positives and must be used as decision support.

**22. What is SHAP?**  
SHapley Additive exPlanations attributes a model prediction to feature contributions relative to a reference/background distribution.

**23. Do SHAP values prove causation?**  
No. They explain model behaviour and associations, not causal effects.

## Clustering

**24. What is K-Means?**  
A centroid-based clustering algorithm that assigns each point to the nearest of k centroids and iteratively updates the centroids.

**25. Why was K-Means selected?**  
It produced two repeatable profiles with useful sample sizes and supports direct `predict` assignment for new incidents. DBSCAN's high-silhouette setting isolated a very small secondary group.

**26. What is the silhouette score?**  
It compares within-cluster cohesion with the distance to the nearest alternative cluster. Values closer to 1 indicate better separation, but it can favour compact or tiny groups.

**27. What is DBSCAN?**  
A density-based clustering algorithm that groups dense regions and labels insufficiently dense points as noise (`-1`).

**28. Why exclude DBSCAN noise from internal cluster metrics?**  
Noise points are not an ordinary cluster. Including them as one cluster would distort the meaning of the metrics; noise percentage is reported separately.

**29. How is a new incident assigned to a K-Means cluster?**  
The saved preprocessing transforms the input, then `KMeans.predict` assigns the nearest centroid. If its nearest-centroid distance exceeds the training 99th-percentile threshold, it is marked out-of-distribution.

**30. What does cluster stability mean?**  
It measures whether repeated clustering runs produce similar partitions. Adjusted Rand Index compares two partitions; 1 indicates identical partitions up to label permutation.

## Priority and resource management

**31. What is the resource priority score?**  
A weighted average of normalized severity, operator-reported disruption, geographic context, historical profile, weather and accessibility criteria.

**32. How are missing priority components handled?**  
They are omitted and the remaining configured weights are re-normalized. The application shows missing components and effective contributions.

**33. Is the priority score a probability?**  
No. It is a transparent configurable decision-support score, not a probability of future harm.

**34. Why separate severity from traffic disruption?**  
The dataset target describes reported traffic impact. The TMC's operational disruption estimate is a separate manually reported criterion. They can overlap, so the report discloses possible double counting.

**35. How does the recommendation engine work?**  
It evaluates configurable rules against incident context and current resource availability, then creates advisory proposals.

**36. Why require human approval?**  
The system is a decision-support tool. Human review prevents a model or rule from independently authorizing real-world resource deployment.

**37. How is inventory consistency enforced?**  
The application and database enforce nonnegative quantities and `available + allocated <= total`. Allocation and release use transactions.

**38. What happens if stock is insufficient?**  
The API rejects the allocation and rolls back the transaction, leaving inventory unchanged.

## Database, API and limitations

**39. Why use MySQL?**  
It provides a relational database for incident, inventory, recommendation, allocation and audit relationships with constraints and transactions.

**40. What is FastAPI used for?**  
It exposes validated REST endpoints for incident operations, model inference, scoring, inventory, allocation, interventions and exports.

**41. What is the role of Pydantic?**  
It validates incoming API request fields and data types.

**42. Why use SQLAlchemy?**  
It maps Python objects to relational tables and provides transaction/session management.

**43. What is the difference between a recommendation and an allocation?**  
A recommendation is a proposal. An allocation is a human-approved inventory change recorded transactionally.

**44. What is the main dataset limitation?**  
The uploaded file is a 500,000-record sample, not the full original dataset, and ends in March 2023.

**45. What is the temporal validation limitation?**  
The Jan–Mar 2023 holdout contains only Severity classes 2 and 4, so it cannot fully evaluate all four classes.

**46. Has MySQL integration been tested?**  
The automated tests used SQLite because a live MySQL server was unavailable in the build environment. MySQL setup and verification instructions are included.

**47. What are future improvements?**  
More representative data, independent temporal/geographic validation, improved minority-class precision, verified DOT inventory, secure authentication, authorized feed integrations and operational validation of priority weights.

**48. How are changes to priority weights and thresholds audited?**  
Each configuration update records the previous value, new value, operator identifier and timestamp in `priority_config_history`.
