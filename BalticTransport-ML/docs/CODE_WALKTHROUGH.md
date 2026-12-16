# Code walkthrough
Open src/experiment.py in VS Code. No app, server, generative model or API is needed.

| Function / block | What to understand |
|---|---|
| seconds | Parses GTFS extended hours, checks minute/second ranges; returns missing for invalid time strings. |
| haversine | Converts coordinates to radians, computes great-circle distance. Sum adjacent stop distances rather than just first to last. |
| read_feed | Reads ZIP directly, joins metadata and stops, validates sequence and selected mandatory inputs, creates one row per trip. |
| route_pattern_groups | Union-find: connects route IDs with identical ordered stop patterns; components are split together. Hash is for equality/grouping, never input. |
| make_pipeline | Fits scaling and one-hot encoding inside training folds, then the estimator; unseen categories are ignored. |
| GroupShuffleSplit | Hold out ~20% of components, not 20% of rows. |
| GridSearchCV | Compares hyperparameter candidates on grouped five-fold training CV. Lowest MAE wins. |
| metrics | MAE, MSE, RMSE and R² on untouched final test data after tuning. |
| diagnostic plots | Training hist/scatter/correlation, then held-out model/actual-predicted/residual and importance plots. |
| route_errors | Aggregates absolute error by held-out route to expose underperforming services. |
| ablation_cv | Compares whether removing start-time encoding changes selected algorithm's training CV MAE; interpret cautiously. |

## Formula sheet
- Duration: (last arrival seconds − first departure seconds)/60.
- MAE = average absolute residual.
- MSE = average squared residual; RMSE = square root of MSE.
- R² = 1 − SSE/SST.
- Residual in figure 06 = scheduled target − prediction (positive means underestimation).
- Distance chain = sum of great-circle stop-to-stop distances.
- Linear Regression estimates coefficients using least squares.

## Small student-owned investigation
1. Run the program and record package versions / checksum.
2. Open results/route_errors.csv and pick route 6200518. In the archived tables, identify names, stop counts and timetable endpoints; compare path/direct distance and errors for its trips. Explain possible causes cautiously.
3. Pick one normal route and compare. Record findings in your own analysis notes and contribution log.
4. Repeat with a second seed or a dated feed only as a clearly labelled sensitivity experiment; never choose a test split for better-looking scores.
5. Explain why all rail records were held out and why the model should not be used for rail without more training data.
