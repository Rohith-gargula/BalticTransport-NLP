"""Estimate scheduled terminal-to-terminal duration from route geometry and start time."""
import argparse
import hashlib
import json
import platform
import re
import time
from pathlib import Path
from zipfile import ZipFile

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import sklearn
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import RandomForestRegressor
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import GroupKFold, GroupShuffleSplit, GridSearchCV
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeRegressor

ROOT = Path(__file__).resolve().parents[1]
SEED = 42
NUM = ["path_km", "direct_km", "stop_count", "departure_sin", "departure_cos"]
CAT = ["route_type"]
FEATURES = NUM + CAT
TARGET = "duration_min"

def seconds(value):
    """GTFS uses service-day time; 25:10:00 is valid."""
    if not isinstance(value, str) or not re.fullmatch(r"\d{1,3}:[0-5]\d:[0-5]\d", value.strip()):
        return np.nan
    h, m, s = map(int, value.split(":"))
    return h * 3600 + m * 60 + s

def haversine(lat1, lon1, lat2, lon2):
    """Great-circle distance in kilometres (not road distance)."""
    a, b = np.radians(lat1), np.radians(lat2)
    dlat = b - a
    dlon = np.radians(lon2) - np.radians(lon1)
    h = np.sin(dlat / 2)**2 + np.cos(a) * np.cos(b) * np.sin(dlon / 2)**2
    return 6371.0088 * 2 * np.arcsin(np.sqrt(np.clip(h, 0, 1)))

def read_feed(path):
    with ZipFile(path) as z:
        def read(name):
            frame = pd.read_csv(z.open(name + ".txt"), dtype=str, encoding="utf-8-sig", skipinitialspace=True)
            frame.columns = frame.columns.str.strip()
            return frame.apply(lambda s: s.str.strip())
        routes, trips, stops, times = [read(n) for n in ("routes", "trips", "stops", "stop_times")]
    audit = {"raw_table_rows": dict(routes=len(routes), trips=len(trips), stops=len(stops), stop_times=len(times)),
             "raw_missing_by_column": {n: (df.isna() | df.eq("")).sum().to_dict()
                 for n, df in zip(("routes","trips","stops","stop_times"), (routes,trips,stops,times))}}
    for name, df, key in [("routes",routes,"route_id"),("trips",trips,"trip_id"),("stops",stops,"stop_id")]:
        orig = len(df)
        df.drop_duplicates(inplace=True)
        audit[name + "_exact_duplicate_rows"] = orig - len(df)
        if df[key].isna().any() or df[key].eq("").any() or df[key].duplicated().any():
            raise ValueError(f"{name} has missing or conflicting primary keys")
    before = len(times)
    times = times.drop_duplicates().copy()
    audit["stop_times_exact_duplicate_rows"] = before - len(times)
    times["sequence"] = pd.to_numeric(times["stop_sequence"], errors="coerce")
    times["arr_sec"] = times["arrival_time"].map(seconds)
    times["dep_sec"] = times["departure_time"].map(seconds)
    for col in ["stop_lat","stop_lon"]:
        stops[col] = pd.to_numeric(stops[col], errors="coerce")
    timetable = times.merge(stops[["stop_id","stop_lat","stop_lon"]], on="stop_id", how="left", validate="many_to_one")
    meta = trips[["trip_id","route_id"]].merge(routes[["route_id","route_type"]], on="route_id", how="left", validate="many_to_one").set_index("trip_id")
    audit["orphan_stop_time_rows"] = int((~timetable.trip_id.isin(meta.index)).sum())
    groups = {k:g for k,g in timetable.groupby("trip_id", sort=False)}
    rows, rejected = [], []
    for trip, row in meta.iterrows():
        g = groups.get(trip)
        reason = None
        if g is None or len(g) < 2:
            reason = "fewer_than_two_stops"
        elif g.sequence.isna().any() or (g.sequence < 0).any() or (g.sequence % 1 != 0).any() or g.sequence.duplicated().any():
            reason = "invalid_stop_sequence"
        elif (not g.stop_lat.between(-90,90).all() or not g.stop_lon.between(-180,180).all()):
            reason = "invalid_or_missing_coordinates"
        elif pd.isna(row.route_type) or row.route_type == "":
            reason = "missing_route_type"
        else:
            g = g.sort_values("sequence")
            start, end = g.dep_sec.iloc[0], g.arr_sec.iloc[-1]
            duration = (end - start)/60
            if not np.isfinite(duration) or duration <= 0:
                reason = "missing_or_nonpositive_duration"
            else:
                lat, lon = g.stop_lat.to_numpy(), g.stop_lon.to_numpy()
                path_km = float(haversine(lat[:-1], lon[:-1], lat[1:], lon[1:]).sum())
                direct_km = float(haversine(lat[0], lon[0], lat[-1], lon[-1]))
                if path_km <= 0:
                    reason = "zero_geometry_distance"
                else:
                    hour = (start / 3600) % 24
                    rows.append(dict(trip_id=trip, route_id=row.route_id, route_type=row.route_type,
                                     path_km=path_km, direct_km=direct_km, stop_count=len(g),
                                     departure_hour=hour, departure_sin=np.sin(2*np.pi*hour/24),
                                     departure_cos=np.cos(2*np.pi*hour/24),
                                     stop_pattern=hashlib.sha256("|".join(g.stop_id).encode()).hexdigest(),
                                     duration_min=duration))
        if reason:
            rejected.append({"trip_id":trip,"reason":reason})
    df = pd.DataFrame(rows)
    dropped = pd.DataFrame(rejected, columns=["trip_id","reason"])
    audit["excluded_by_reason"] = dropped.reason.value_counts().to_dict()
    audit["trip_rows_retained"] = len(df)
    audit["routes_retained"] = df.route_id.nunique()
    return df, dropped, audit

def route_pattern_groups(df):
    """Connect route IDs sharing an identical ordered stop pattern."""
    parent = {r:r for r in df.route_id.unique()}
    def find(r):
        while parent[r] != r:
            parent[r] = parent[parent[r]]
            r = parent[r]
        return r
    for _, subset in df.groupby("stop_pattern"):
        ids = sorted(subset.route_id.unique())
        for r in ids[1:]:
            a,b = find(ids[0]),find(r)
            if a != b:
                parent[max(a,b)] = min(a,b)
    return df.route_id.map(find)

def make_pipeline(model, nums):
    prep = ColumnTransformer([("numeric", StandardScaler(), nums),
                              ("mode", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CAT)])
    return Pipeline([("preprocess", prep), ("model", model)])

def metrics(y, pred):
    mse = mean_squared_error(y, pred)
    return dict(mae_min=mean_absolute_error(y,pred), mse_min2=mse, rmse_min=np.sqrt(mse), r2=r2_score(y,pred))

def save_plot(out, name):
    plt.tight_layout()
    plt.savefig(out / name, dpi=170, bbox_inches="tight")
    plt.close()

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=ROOT/"data/gtfs-latvia-lv.zip")
    parser.add_argument("--out", type=Path, default=ROOT/"results")
    parser.add_argument("--jobs", type=int, default=2)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    figs = args.out / "figures"
    figs.mkdir(exist_ok=True)
    df, dropped, audit = read_feed(args.data)
    df["route_group"] = route_pattern_groups(df)
    df.to_csv(args.out/"trip_features.csv",index=False)
    dropped.to_csv(args.out/"excluded_trips.csv",index=False)
    # Group split: neither route ID nor identical stop pattern may overlap. No identifiers become predictors.
    train_idx, test_idx = next(GroupShuffleSplit(n_splits=1,test_size=.2,random_state=SEED).split(df, groups=df.route_group))
    train, test = df.iloc[train_idx].copy(), df.iloc[test_idx].copy()
    assert set(train.route_id).isdisjoint(test.route_id)
    assert set(train.stop_pattern).isdisjoint(test.stop_pattern)
    df.assign(split=np.where(df.index.isin(train_idx),"train","test"))[["trip_id","route_id","route_group","stop_pattern","split"]].to_csv(args.out/"split.csv",index=False)
    audit.update(train_trips=len(train), test_trips=len(test), train_routes=train.route_id.nunique(),
                 test_routes=test.route_id.nunique(), train_route_groups=train.route_group.nunique(), test_route_groups=test.route_group.nunique(), shared_stop_patterns=len(set(train.stop_pattern)&set(test.stop_pattern)),
                 archive_sha256=hashlib.sha256(args.data.read_bytes()).hexdigest(),
                 python=platform.python_version(), sklearn=sklearn.__version__,
                 numpy=np.__version__, pandas=pd.__version__, platform=platform.platform(), jobs=args.jobs)
    # Outlier flags using TRAIN IQR only. Keep valid long journeys, never trim test by target.
    for col in ["path_km","stop_count",TARGET]:
        q1,q3 = train[col].quantile([.25,.75])
        iqr=q3-q1
        audit[col+"_train_iqr_flags"]=int(((train[col]<q1-1.5*iqr)|(train[col]>q3+1.5*iqr)).sum())
    (args.out/"audit.json").write_text(json.dumps(audit,indent=2,default=lambda x: int(x)))
    cols = ["path_km","direct_km","stop_count","departure_hour",TARGET]
    train[cols].describe().to_csv(args.out/"training_descriptive_stats.csv")
    corr = train[cols].corr()
    corr.to_csv(args.out/"training_correlations.csv")
    plt.figure(figsize=(7,4)); plt.hist(train[TARGET],bins=35,color="#245a81"); plt.xlabel("Scheduled minutes"); plt.ylabel("Training trips"); plt.title("Training journey duration distribution")
    save_plot(figs,"01_duration_distribution.png")
    plt.figure(figsize=(7,4)); plt.scatter(train.path_km, train[TARGET],alpha=.3,s=10,color="#245a81"); plt.xlabel("Stop-chain distance (km)"); plt.ylabel("Scheduled minutes"); plt.title("Bivariate relationship: distance and duration")
    save_plot(figs,"02_distance_duration.png")
    plt.figure(figsize=(7,5)); plt.imshow(corr,vmin=-1,vmax=1,cmap="RdBu_r"); plt.colorbar(label="Pearson r")
    plt.xticks(range(len(cols)),cols,rotation=35,ha="right"); plt.yticks(range(len(cols)),cols)
    for i in range(len(cols)):
        for j in range(len(cols)):
            v=corr.iloc[i,j]; plt.text(j,i,f"{v:.2f}",ha="center",va="center",color="white" if abs(v)>.65 else "black")
    plt.title("Training correlations")
    save_plot(figs,"03_correlations.png")
    # Hyperparameters chosen using train-only grouped CV, scoring by MAE.
    configs = [
        ("Median baseline", DummyRegressor(strategy="median"), {}),
        ("Linear regression",LinearRegression(), {}),
        ("Decision tree",DecisionTreeRegressor(random_state=SEED),{"model__max_depth":[4,8,12,None],"model__min_samples_leaf":[5,15]}),
        ("Random forest",RandomForestRegressor(n_estimators=100,random_state=SEED,n_jobs=1),{"model__max_depth":[8,16,None],"model__min_samples_leaf":[2,8]})]
    cv=GroupKFold(n_splits=5)
    results, estimators, cvrows = [], {}, []
    predictions=test[["trip_id","route_id",TARGET]].copy()
    for name, model, grid in configs:
        pipe=make_pipeline(model,NUM)
        search=GridSearchCV(pipe,grid,cv=cv,scoring="neg_mean_absolute_error",n_jobs=args.jobs,refit=True)
        t0=time.perf_counter()
        search.fit(train[FEATURES],train[TARGET],groups=train.route_group)
        tune_seconds=time.perf_counter()-t0
        fitted=search.best_estimator_
        t0=time.perf_counter()
        pred=fitted.predict(test[FEATURES])
        batch_ms=(time.perf_counter()-t0)*1000
        row=dict(model=name,cv_mae_min=-search.best_score_,cv_mae_sd=search.cv_results_["std_test_score"][search.best_index_],
                 **metrics(test[TARGET],pred),search_seconds=tune_seconds,refit_seconds=search.refit_time_,
                 test_batch_ms=batch_ms,best_params=json.dumps(search.best_params_))
        results.append(row)
        estimators[name]=fitted
        predictions[name]=pred
        for p,m,s in zip(search.cv_results_["params"],search.cv_results_["mean_test_score"],search.cv_results_["std_test_score"]):
            cvrows.append(dict(model=name,params=json.dumps(p),cv_mae_min=-m,cv_mae_sd=s))
        print(name, row, flush=True)
    scores=pd.DataFrame(results)
    scores.to_csv(args.out/"model_comparison.csv",index=False)
    pd.DataFrame(cvrows).to_csv(args.out/"cv_candidates.csv",index=False)
    predictions.to_csv(args.out/"test_predictions.csv",index=False)
    best=scores.loc[scores.cv_mae_min.idxmin(),"model"]
    # Model selection is by CV; test is reported only for final assessment.
    (args.out/"selection.json").write_text(json.dumps({"selected_by_training_cv":best,"criterion":"lowest grouped training CV MAE"},indent=2))
    plt.figure(figsize=(8,4)); x=np.arange(len(scores)); plt.bar(x-.18,scores.cv_mae_min,.36,label="Train CV MAE",color="#91b4cc"); plt.bar(x+.18,scores.mae_min,.36,label="Held-out MAE",color="#245a81"); plt.xticks(x,scores.model,rotation=15,ha="right"); plt.ylabel("MAE (minutes)"); plt.legend(); plt.title("Model comparison")
    save_plot(figs,"04_model_comparison.png")
    fig,ax=plt.subplots(figsize=(6,5)); actual=test[TARGET]; pred=predictions[best]; lim=max(actual.max(),pred.max()); ax.scatter(actual,pred,alpha=.35,s=16,color="#245a81"); ax.plot([0,lim],[0,lim],"--",color="#e27a42"); ax.set(xlabel="Actual scheduled duration (min)",ylabel="Predicted duration (min)",title=f"Held-out routes: {best}")
    save_plot(figs,"05_actual_predicted.png")
    plt.figure(figsize=(7,4)); plt.scatter(pred,actual-pred,alpha=.3,s=13,color="#245a81"); plt.axhline(0,color="#e27a42",ls="--"); plt.xlabel("Predicted minutes"); plt.ylabel("Actual minus predicted (min)"); plt.title("Held-out residuals")
    save_plot(figs,"06_residuals.png")
    # Permutation importance on held-out set, diagnostic only; correlated features complicate interpretation.
    imp=permutation_importance(estimators[best],test[FEATURES],test[TARGET],scoring="neg_mean_absolute_error",n_repeats=5,random_state=SEED,n_jobs=1)
    importance=pd.DataFrame({"feature":FEATURES,"mae_increase_min":imp.importances_mean,"sd":imp.importances_std}).sort_values("mae_increase_min")
    importance.to_csv(args.out/"permutation_importance.csv",index=False)
    plt.figure(figsize=(7,4)); plt.barh(importance.feature,importance.mae_increase_min,xerr=importance.sd,color="#245a81"); plt.xlabel("Increase in MAE (minutes)"); plt.title("Held-out permutation importance (diagnostic)")
    save_plot(figs,"07_importance.png")
    # Route-level error helps reveal errors concealed by trip-weighted averages.
    errors=test[["route_id",TARGET]].copy()
    errors["abs_error_min"]=abs(actual-pred)
    by_route=errors.groupby("route_id").agg(trips=(TARGET,"size"),mean_duration_min=(TARGET,"mean"),mae_min=("abs_error_min","mean")).sort_values("mae_min",ascending=False)
    by_route.to_csv(args.out/"route_errors.csv")
    errors["route_type"] = test.route_type
    errors.groupby("route_type").abs_error_min.agg(trips="size",mae_min="mean",max_abs_error_min="max").to_csv(args.out/"mode_errors.csv")
    print("Selected by CV:",best,"; route-macro MAE:",by_route.mae_min.mean(),flush=True)
    # A priori ablation: does departure information help the chosen model on training CV?
    from sklearn.base import clone
    from sklearn.model_selection import cross_val_score
    ablation=[]
    for label, nums in [("geometry_only", NUM[:3]), ("geometry_and_time", NUM)]:
        pipeline=make_pipeline(clone(estimators[best].named_steps["model"]),nums)
        v=-cross_val_score(pipeline,train[FEATURES],train[TARGET],groups=train.route_group,cv=cv,scoring="neg_mean_absolute_error",n_jobs=args.jobs)
        ablation.append(dict(feature_set=label,cv_mae_min=v.mean(),cv_mae_sd=v.std()))
    pd.DataFrame(ablation).to_csv(args.out/"ablation_cv.csv",index=False)

if __name__ == "__main__":
    main()
