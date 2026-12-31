# BalticTransport-ML

![Journey project cover](https://raw.githubusercontent.com/Rohith-gargula/Rohith-gargula/main/gallery/Journey-cover.svg)


Predictive modelling of scheduled public transport journey duration in Latvia using traditional supervised regression.

**Research question:** How accurately can the planned end-to-end running time of a previously unseen route be estimated from its planned stop sequence, approximate geometry, service type and departure hour?

**Scope:** This is a timetable-planning/provisional estimate experiment. The target is scheduled last-stop arrival minus first-stop departure. It is not a forecast of live delays, congestion, punctuality, demand or actual travel times. If published arrival and departure times are already available, direct subtraction is exact and ML adds no benefit; the proposed use is when a new route's timings have not yet been set.

## Run locally
Python 3.12 recommended. The exact ATD archive is included (28 MB). From this folder:
```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS/Linux instead:
# source .venv/bin/activate
python -m pip install -r requirements.txt
python src/experiment.py --jobs 2
python -m unittest discover -s tests -v
```
If PowerShell activation is restricted, use `.venv\Scripts\python.exe -m pip install -r requirements.txt` and `.venv\Scripts\python.exe src/experiment.py --jobs 2` directly. Python on Windows may be invoked as `py -3.12`. Use `--jobs 1` for low-memory systems. Re-running overwrites results in the default folder; use `--out results_second_run` to preserve the original.

## Pipeline
1. Read routes, trips, stops and stop-times directly from the ZIP. Strip formatting whitespace; preserve ID strings. Check duplicates and foreign keys. Reject trips with invalid geometry, missing endpoint times or nonpositive duration.
2. Sort stops by sequence and derive minutes using service-day times (hours can exceed 24). Calculate summed great-circle distance between consecutive stops and direct endpoint distance, stop count, sine/cosine departure hour and route type. Route geometry distance is an approximation, not the actual road-network length.
3. Group holdout by connected route IDs sharing exact ordered stop patterns (seed 42, 20% of groups); training only exploratory charts, descriptive statistics and five-fold grouped CV. Same journey identifiers never become inputs. Preprocessing fits only within each training fold.
4. Baseline median, Linear Regression, Decision Tree and Random Forest. Choose tree depth and leaf size by grouped CV MAE; keep test routes outside tuning and select the best algorithm by training CV.
5. Report held-out MAE, MSE, RMSE, R², runtime, route-wise errors, predicted-vs-target plot, residuals and permutation importance. No fabricated metrics. Geometry/time ablation on training CV is exploratory after selection, not an independent test.

## Files
- `src/experiment.py`: full experiment, with helper functions.
- `tests/test_experiment.py`: tests for service-day time, distance, feature allowlist and route separation.
- `data/gtfs-latvia-lv.zip`: exact archived ATD feed.
- `results/`: audit, features, train/test assignment, training statistics, CV candidate scores, held-out predictions, model evaluation and charts.
- `docs/SOURCES.md`: source audit, attribution, references, contribution log.
- `docs/REPORT_FRAMEWORK.md`: prompts and evidence for a 2,000-word student-authored report.
- `docs/PRESENTATION_PREP.md`: slide sequence and viva practice.

## Publish your own project on GitHub
Check the course policy on public repositories before uploading. Create a new empty repository (or private repo if required), then run:
```bash
git init
git add .
git commit -m "Add scheduled-duration regression experiment"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/BalticTransport-ML.git
git push -u origin main
```
The dataset is under CC0 as indicated by the official catalogue; preserve attribution. No API key, chatbot, LLM or generative AI runtime is required. The experiment is a guided implementation, so review, rerun and document your own work before submission.

## Important limits
Route IDs sharing exact ordered stop patterns are grouped together, but routes may still share partial or reversed patterns and geography; results are not proof of generalization to entirely new regions. An initial route-ID split revealed four shared patterns; the final split was strengthened on this structural audit, not by comparing model scores. A single archive does not measure temporal generalization. Trip rows represent timetable templates rather than daily passenger journeys. Outlier flags are descriptive; valid long journeys are retained. Results and runtimes describe this archive and machine only.
