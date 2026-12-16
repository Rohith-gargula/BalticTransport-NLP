# Validation record
- Executed against the included real ATD archived GTFS feed.
- Original exploratory route-ID split exposed four cross-split exact ordered stop patterns; final stricter connected-group split eliminates exact pattern overlap.
- Final evaluation completed; four automated tests passed (tests/test_results.txt).
- Full rerun to a fresh output directory reproduced split.csv, test_predictions.csv, ablation_cv.csv, mode_errors.csv, all model performance metrics and chosen hyperparameters (within floating-point tolerance). Runtime measurements naturally differ.
- Seven output charts visually inspected.
- Limitations: code not tested on Windows, original upstream repository not executed, only a dated ATD archive available, no independent temporal or geographical validation, rail absent in training. Source provenance documented.
