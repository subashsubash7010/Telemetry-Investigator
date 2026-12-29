"""Business logic: datasets, preprocessing, analysis runs, series, statistics, analytics."""
from __future__ import annotations

import logging
import time
from datetime import datetime

import numpy as np
import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import Analysis, Anomaly, AppSetting, Dataset, Investigation
from ..ml.detector import run_detection
from ..ml.evaluation import evaluate_detection
from ..ml.multivariate import analyze
from ..ml.rootcause import investigate
from ..schemas.config import DetectionConfig, SettingsPayload
from ..utils.errors import NotFoundError, ValidationFailed
from ..utils.serialization import jsonable
from . import storage
from .preprocessing import preprocess

logger = logging.getLogger("telemetry.service")
TRUTH_COLUMNS = ["label", "fault_channel", "anomaly_type"]


# ------------------------------- settings ---------------------------------- #
def get_settings(db: Session) -> SettingsPayload:
    row = db.get(AppSetting, "defaults")
    return SettingsPayload(**row.value) if row else SettingsPayload()


def save_settings(db: Session, payload: SettingsPayload) -> SettingsPayload:
    row = db.get(AppSetting, "defaults")
    value = payload.model_dump()
    if row:
        row.value = value
    else:
        db.add(AppSetting(key="defaults", value=value))
    db.commit()
    return payload


# ------------------------------- datasets ---------------------------------- #
def create_dataset(db: Session, name: str, source: str, df: pd.DataFrame, report: dict) -> Dataset:
    channels = report["channels"]
    ds = Dataset(
        name=name,
        source=source,
        n_records=len(df),
        channels=channels,
        has_ground_truth=bool(report.get("has_ground_truth")),
        time_start=df["timestamp"].min().to_pydatetime(),
        time_end=df["timestamp"].max().to_pydatetime(),
        validation_report=report,
    )
    db.add(ds)
    db.commit()
    db.refresh(ds)
    keep = ["timestamp", *channels] + [c for c in TRUTH_COLUMNS if c in df.columns]
    storage.delete_dataset_files(ds.id)  # remove stale files if an id was re-used after deletion
    storage.save_dataset_frame(ds.id, df[keep], "raw")
    logger.info("Created dataset %s (%s, %d records)", ds.id, source, len(df))
    return ds


def get_dataset(db: Session, dataset_id: int) -> Dataset:
    ds = db.get(Dataset, dataset_id)
    if ds is None:
        raise NotFoundError(f"Dataset {dataset_id} was not found.")
    return ds


def run_preprocessing(db: Session, ds: Dataset, max_gap: int) -> dict:
    raw = storage.load_dataset_frame(ds.id, "raw")
    clean, report = preprocess(raw, ds.channels, max_gap=max_gap)
    if len(clean) < 20:
        raise ValidationFailed("Fewer than 20 records remain after preprocessing; the data cannot be analysed.")
    storage.save_dataset_frame(ds.id, clean, "clean")
    ds.preprocess_report = report
    ds.n_records = len(clean)
    ds.time_start = clean["timestamp"].min().to_pydatetime()
    ds.time_end = clean["timestamp"].max().to_pydatetime()
    db.commit()
    return report


def dataset_page(ds: Dataset, offset: int, limit: int, start: datetime | None, end: datetime | None) -> dict:
    kind = "clean" if storage.has_clean_frame(ds.id) else "raw"
    df = storage.load_dataset_frame(ds.id, kind)
    df = _time_filter(df, start, end)
    total = len(df)
    page = df.iloc[offset : offset + limit]
    rows = []
    for rec in page.to_dict(orient="records"):
        rows.append(jsonable(rec))
    return {"source_file": kind, "total": total, "offset": offset, "limit": limit, "columns": list(df.columns), "rows": rows}


def delete_dataset(db: Session, ds: Dataset) -> None:
    for a in list(ds.analyses):
        storage.delete_analysis_files(a.id)
    storage.delete_dataset_files(ds.id)
    db.delete(ds)
    db.commit()


# ------------------------------- analyses ---------------------------------- #
def _time_filter(df: pd.DataFrame, start: datetime | None, end: datetime | None) -> pd.DataFrame:
    if start is not None:
        df = df[df["timestamp"] >= pd.Timestamp(start)]
    if end is not None:
        df = df[df["timestamp"] <= pd.Timestamp(end)]
    return df


def run_analysis(db: Session, ds: Dataset, config: DetectionConfig, max_gap: int) -> Analysis:
    t0 = time.perf_counter()
    if not storage.has_clean_frame(ds.id):
        run_preprocessing(db, ds, max_gap)
    df = storage.load_dataset_frame(ds.id, "clean").reset_index(drop=True)

    channels = config.channels or list(ds.channels)
    unknown = [c for c in channels if c not in ds.channels]
    if unknown:
        raise ValidationFailed(f"Unknown channel(s): {', '.join(unknown)}", {"available": ds.channels})
    if len(df) < 50:
        raise ValidationFailed("At least 50 records are needed to run anomaly detection.")

    result = run_detection(df, channels, config)
    intervals = [(i["start_index"], i["end_index"]) for i in result.intervals]
    investigations = investigate(df, channels, result, config.window_size)

    points = df[["timestamp", *channels]].copy()
    points["score"] = result.scores
    points["is_anomaly"] = result.flags.astype(int)
    for col in TRUTH_COLUMNS:
        if col in df.columns:
            points[col] = df[col]

    evaluation_available = "label" in df.columns
    summary = {
        "dataset_name": ds.name,
        "channels": channels,
        "n_records": int(len(df)),
        "n_train": int(result.n_train),
        "n_anomalous_records": int(result.flags.sum()),
        "n_normal_records": int((~result.flags).sum()),
        "anomaly_percentage": float(result.flags.mean() * 100.0),
        "n_intervals": len(result.intervals),
        "severity_counts": _severity_counts(result.intervals),
        "threshold": result.threshold,
        "max_score": float(result.scores.max()),
        "time_start": df["timestamp"].iloc[0],
        "time_end": df["timestamp"].iloc[-1],
        "evaluation_available": bool(evaluation_available),
        "duration_seconds": round(time.perf_counter() - t0, 3),
    }

    analysis = Analysis(dataset_id=ds.id, status="completed", config=config.model_dump(), summary=jsonable(summary))
    db.add(analysis)
    db.flush()
    anomaly_rows = []
    for iv in result.intervals:
        row = Anomaly(
            analysis_id=analysis.id,
            start_time=df["timestamp"].iloc[iv["start_index"]].to_pydatetime(),
            end_time=df["timestamp"].iloc[iv["end_index"]].to_pydatetime(),
            **iv,
        )
        db.add(row)
        anomaly_rows.append(row)
    db.flush()
    for row, inv in zip(anomaly_rows, investigations):
        db.add(Investigation(analysis_id=analysis.id, anomaly_id=row.id, candidates=jsonable(inv["candidates"]), method=inv["method"]))
    db.commit()
    db.refresh(analysis)
    storage.save_points(analysis.id, points)
    logger.info("Analysis %s completed: %d intervals in %.2fs", analysis.id, len(result.intervals), summary["duration_seconds"])
    return analysis


def _severity_counts(intervals: list[dict]) -> dict:
    counts = {"Low": 0, "Medium": 0, "High": 0, "Critical": 0}
    for i in intervals:
        counts[i["severity"]] += 1
    return counts


def get_analysis(db: Session, analysis_id: int) -> Analysis:
    a = db.get(Analysis, analysis_id)
    if a is None:
        raise NotFoundError(f"Analysis {analysis_id} was not found.")
    return a


def delete_analysis(db: Session, a: Analysis) -> None:
    storage.delete_analysis_files(a.id)
    db.delete(a)
    db.commit()


def _points(a: Analysis) -> pd.DataFrame:
    try:
        return storage.load_points(a.id)
    except FileNotFoundError as exc:
        raise NotFoundError(f"Result data for analysis {a.id} is missing; please re-run the analysis.") from exc


def channels_of(a: Analysis) -> list[str]:
    return list(a.summary["channels"])


def anomalies_with_top(db: Session, a: Analysis, start=None, end=None, severity: str | None = None, limit: int = 500):
    q = select(Anomaly).where(Anomaly.analysis_id == a.id).order_by(Anomaly.start_index)
    if severity:
        q = q.where(Anomaly.severity == severity)
    if start is not None:
        q = q.where(Anomaly.end_time >= start)
    if end is not None:
        q = q.where(Anomaly.start_time <= end)
    rows = list(db.scalars(q.limit(limit)))
    inv = {i.anomaly_id: i for i in db.scalars(select(Investigation).where(Investigation.analysis_id == a.id))}
    out = []
    for r in rows:
        top = None
        if r.id in inv and inv[r.id].candidates:
            c = inv[r.id].candidates[0]
            top = {"channel": c["channel"], "evidence_score": c["evidence_score"], "direction": c["direction"]}
        data = {col.name: getattr(r, col.name) for col in Anomaly.__table__.columns}
        data["top_candidate"] = top
        out.append(data)
    return out


def series(a: Analysis, start, end, max_points: int) -> dict:
    pts = _points(a).reset_index(names="index")
    pts = _time_filter(pts, start, end)
    total = len(pts)
    flagged_idx = set(pts.loc[pts["is_anomaly"] == 1, "index"])
    if total > max_points:
        step = int(np.ceil(total / max_points))
        keep = set(pts["index"].iloc[::step]) | flagged_idx
        pts = pts[pts["index"].isin(keep)]
    channels = channels_of(a)
    return {
        "analysis_id": a.id,
        "total_in_range": total,
        "returned": int(len(pts)),
        "threshold": a.summary["threshold"],
        "indices": pts["index"].tolist(),
        "timestamps": [t.isoformat() for t in pts["timestamp"]],
        "channels": {c: jsonable(pts[c].to_numpy()) for c in channels},
        "scores": jsonable(pts["score"].to_numpy()),
        "is_anomaly": pts["is_anomaly"].astype(int).tolist(),
    }


def stats(db: Session, a: Analysis, start, end) -> dict:
    pts = _time_filter(_points(a), start, end)
    total = len(pts)
    flagged = int(pts["is_anomaly"].sum())
    intervals = anomalies_with_top(db, a, start, end, limit=100000)
    counts = {"Low": 0, "Medium": 0, "High": 0, "Critical": 0}
    for i in intervals:
        counts[i["severity"]] += 1
    return {
        "analysis_id": a.id,
        "total_records": total,
        "normal_records": total - flagged,
        "anomalous_records": flagged,
        "anomaly_percentage": (flagged / total * 100.0) if total else 0.0,
        "anomaly_intervals": len(intervals),
        "severity_counts": counts,
        "threshold": a.summary["threshold"],
        "range_start": pts["timestamp"].min().isoformat() if total else None,
        "range_end": pts["timestamp"].max().isoformat() if total else None,
    }


def investigations_for(db: Session, a: Analysis, anomaly_id: int | None = None) -> list[dict]:
    q = select(Investigation, Anomaly).join(Anomaly, Investigation.anomaly_id == Anomaly.id).where(Investigation.analysis_id == a.id)
    if anomaly_id is not None:
        q = q.where(Anomaly.id == anomaly_id)
    q = q.order_by(Anomaly.start_index)
    out = []
    for inv, an in db.execute(q).all():
        out.append(
            {
                "anomaly_id": an.id,
                "start_index": an.start_index,
                "end_index": an.end_index,
                "start_time": an.start_time.isoformat(),
                "end_time": an.end_time.isoformat(),
                "severity": an.severity,
                "peak_score": an.peak_score,
                "candidates": inv.candidates,
                "method": inv.method,
            }
        )
    if anomaly_id is not None and not out:
        raise NotFoundError(f"Anomaly {anomaly_id} was not found in analysis {a.id}.")
    return out


def analytics(db: Session, a: Analysis) -> dict:
    pts = _points(a)
    channels = channels_of(a)
    intervals = [(r.start_index, r.end_index) for r in db.scalars(select(Anomaly).where(Anomaly.analysis_id == a.id).order_by(Anomaly.start_index))]
    multi = analyze(pts, channels, intervals)

    scores = pts["score"].to_numpy()
    hist, edges = np.histogram(scores, bins=30)
    top_counts = {c: 0 for c in channels}
    for inv in db.scalars(select(Investigation).where(Investigation.analysis_id == a.id)):
        if inv.candidates:
            top_counts[inv.candidates[0]["channel"]] += 1
    return jsonable(
        {
            "analysis_id": a.id,
            **multi,
            "score_histogram": {"counts": hist.tolist(), "bin_edges": edges.tolist(), "threshold": a.summary["threshold"]},
            "top_candidate_counts": top_counts,
        }
    )


def evaluation(db: Session, a: Analysis) -> dict:
    pts = _points(a)
    if "label" not in pts.columns:
        return {"available": False, "message": "This dataset has no ground-truth 'label' column, so no evaluation is possible."}
    anomalies = list(db.scalars(select(Anomaly).where(Anomaly.analysis_id == a.id).order_by(Anomaly.start_index)))
    intervals = [(r.start_index, r.end_index) for r in anomalies]
    ev = evaluate_detection(pts["label"].to_numpy(), pts["is_anomaly"].to_numpy().astype(bool), intervals, a.summary["n_train"])

    ranking = {"events_evaluated": 0, "top1_hits": 0, "top3_hits": 0}
    if "fault_channel" in pts.columns:
        inv_by = {i.anomaly_id: i for i in db.scalars(select(Investigation).where(Investigation.analysis_id == a.id))}
        for r in anomalies:
            if r.end_index < a.summary["n_train"]:
                continue
            seg = pts.iloc[r.start_index : r.end_index + 1]
            truth = seg[(seg["label"] == 1) & (seg["fault_channel"] != "")]
            if truth.empty or r.id not in inv_by:
                continue
            fault = truth["fault_channel"].mode().iloc[0]
            names = [c["channel"] for c in inv_by[r.id].candidates]
            ranking["events_evaluated"] += 1
            ranking["top1_hits"] += int(names[:1] == [fault])
            ranking["top3_hits"] += int(fault in names[:3])
        n = ranking["events_evaluated"]
        ranking["top1_rate"] = ranking["top1_hits"] / n if n else None
        ranking["top3_rate"] = ranking["top3_hits"] / n if n else None
    return jsonable(
        {
            "available": True,
            "note": (
                "Computed against the labels stored with this dataset. For simulated data the labels are the injected "
                "faults; results describe this dataset only and are not evidence of performance on real spacecraft."
            ),
            "detection": ev,
            "ranking": ranking,
            "train_fraction": a.config.get("train_fraction"),
        }
    )


# ------------------------------- reset ------------------------------------- #
def reset(db: Session, scope: str) -> dict:
    n_an = n_ds = 0
    for a in list(db.scalars(select(Analysis))):
        delete_analysis(db, a)
        n_an += 1
    if scope == "all":
        for ds in list(db.scalars(select(Dataset))):
            delete_dataset(db, ds)
            n_ds += 1
    return {"analyses_deleted": n_an, "datasets_deleted": n_ds}
