# Sources and contribution record

## Existing repository audit
- Repository: https://github.com/Rohith-gargula/BalticTransport-NLP
- Reviewed commit: 6cfc04be4cfdbf02c0b26a003cf853705c51bab5
- Reviewed README and source files `src/gtfs_analysis.py`, `src/train_baseline.py`, `src/train_xlmr.py`, `src/app.py`; inspected the repository tree. The original source was not run.
- `gtfs_analysis.py` loads GTFS, checks key integrity and produces descriptive summaries by route, stop, hour, calendar and type.
- `train_baseline.py` implements a TF-IDF / logistic regression text classifier with a minimum-data check; the README describes the 12 artificial smoke-test texts. These are not a suitable regression dataset.
- `train_xlmr.py` is an explicit placeholder. `app.py` presents reports and a text-classification interface.
- The raw feed is not present in the repository tree (only .gitkeep). No existing source code, demo, plots or text dataset is included in this predictive extension.
- The present implementation is newly written assisted code, not proof of unaided student authorship. Cite the conceptual starting point and record any assistance according to course policy. Confirm permission to build on another student's work if applicable. Do not copy their report or claim their work as yours.

## Dataset provenance
Publisher: VSIA Autotransporta direkcija (ATD), Latvia. Official catalogue: https://data.gov.lv/dati/eng/dataset/atd-gtfs (CC0 1.0).
Official producer URL: https://www.atd.lv/sites/default/files/GTFS/gtfs-latvia-lv.zip (direct access failed during preparation).
Archived publisher feed: Mobility Database, official feed mdb-992, archive retrieved by Mobility Database on 21 October 2026:
https://files.mobilitydatabase.org/mdb-992/mdb-992-202610210125/mdb-992-202610210125.zip
Dataset metadata: https://mobilitydatabase.org/feeds/gtfs/mdb-992
The included ZIP is the archived feed, not synthetic data or actual live vehicle observations. SHA-256 is recorded in results/audit.json. Use this same snapshot for reproducing the provided results.

## References to verify and use in your own report
Harvard author-date starting list; verify access dates and formatting with your lecturer. UWE now uses Cite Them Right Harvard from September 2026, but the coursework specification says UWE Harvard. Confirm which variant is expected.

- Autotransporta direkcija (2018) *Autobusu kustības saraksts starppilsētu un vietējās nozīmes maršrutos (GTFS formātā)* [dataset]. Latvijas Atvērto datu portāls. Available at: https://data.gov.lv/dati/eng/dataset/atd-gtfs (Accessed: 16 December 2026).
- MobilityData (2026) *Valsts SIA Autotransporta Direkcija (ATD): GTFS schedule feed mdb-992*, 21 October 2026 snapshot [dataset archive]. Available at: https://mobilitydatabase.org/feeds/gtfs/mdb-992 (Accessed: 16 December 2026).
- MobilityData (n.d.) *GTFS Schedule reference*. Available at: https://gtfs.org/documentation/schedule/reference/ (Accessed: 16 December 2026).
- Gargula, R. (n.d.) *BalticTransport-NLP* [GitHub repository]. Commit 6cfc04be4cfdbf02c0b26a003cf853705c51bab5. Available at: https://github.com/Rohith-gargula/BalticTransport-NLP/tree/6cfc04be4cfdbf02c0b26a003cf853705c51bab5 (Accessed: 16 December 2026).
- Breiman, L. (2001) 'Random forests', *Machine Learning*, 45(1), pp. 5–32. doi: 10.1023/A:1010933404324.
- Scikit-learn developers (n.d.) *GroupKFold*. Available at: https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.GroupKFold.html (Accessed: 16 December 2026).
- UWE Bristol (n.d.) *Cite Them Right Harvard*. Available at: https://www.uwe.ac.uk/study/study-support/study-skills/referencing/cite-them-right-harvard (Accessed: 16 December 2026).

Refer to ATD when describing the data; GTFS reference for stop ordering and service-day time; Gargula for existing design; Breiman for random forests; scikit-learn for grouped CV. Add literature on transport timetable planning that you personally read and use.

## Student contribution log (complete this honestly)
| Date | Task you personally completed | Evidence (commit, output, notes) |
|---|---|---|
| | Ran experiment independently | |
| | Reviewed and modified code | |
| | Investigated one high-error route | |
| | Interpreted metrics and trade-offs | |
| | Wrote and checked report | |
