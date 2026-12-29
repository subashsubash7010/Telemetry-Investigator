"""CSV exports and PDF report generation."""
from __future__ import annotations

import io
from datetime import datetime, timezone
from xml.sax.saxutils import escape

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy.orm import Session

from ..models import Analysis, Dataset
from . import analysis_service as svc
from . import storage

LIMITATIONS = [
    "Anomaly scores and candidate rankings are statistical outputs. They do not prove the physical cause of a spacecraft fault.",
    "Correlation and temporal precedence can identify possible contributing factors but cannot independently establish causation.",
    "The Isolation Forest is unsupervised: 'anomalous' means statistically unusual relative to the training portion of this dataset, not necessarily faulty.",
    "Severity is relative to the largest score in the same dataset and is not an engineering severity rating.",
    "Thresholds depend on the configured contamination; different settings can change which intervals are reported.",
    "Results from simulated data describe the simulator and its injected faults only and must not be read as performance on real spacecraft telemetry.",
    "Operating-mode changes or commands that are not part of the data may appear as anomalies.",
]


def anomalies_csv(db: Session, a: Analysis) -> str:
    rows = []
    for r in svc.anomalies_with_top(db, a, limit=100000):
        top = r["top_candidate"] or {}
        rows.append(
            {
                "anomaly_id": r["id"],
                "start_time": r["start_time"].isoformat(),
                "end_time": r["end_time"].isoformat(),
                "n_points": r["n_points"],
                "n_flagged": r["n_flagged"],
                "peak_score": round(r["peak_score"], 6),
                "mean_score": round(r["mean_score"], 6),
                "severity_index": round(r["severity_index"], 4),
                "severity": r["severity"],
                "top_candidate_channel": top.get("channel", ""),
                "top_candidate_evidence_score": top.get("evidence_score", ""),
            }
        )
    cols = ["anomaly_id", "start_time", "end_time", "n_points", "n_flagged", "peak_score", "mean_score",
            "severity_index", "severity", "top_candidate_channel", "top_candidate_evidence_score"]
    return pd.DataFrame(rows, columns=cols).to_csv(index=False)


def records_csv(a: Analysis) -> str:
    pts = storage.load_points(a.id).reset_index(names="record_index")
    out = pts[pts["is_anomaly"] == 1]
    drop = [c for c in ("label", "fault_channel", "anomaly_type") if c in out.columns]
    return out.drop(columns=drop).to_csv(index=False)


def report_data(db: Session, a: Analysis, ds: Dataset) -> dict:
    anomalies = svc.anomalies_with_top(db, a, limit=100000)
    invs = svc.investigations_for(db, a)
    evaluation = svc.evaluation(db, a)
    return {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "dataset": {
            "id": ds.id,
            "name": ds.name,
            "source": ds.source,
            "records": ds.n_records,
            "channels": ds.channels,
            "time_start": ds.time_start.isoformat() if ds.time_start else None,
            "time_end": ds.time_end.isoformat() if ds.time_end else None,
            "validation_warnings": ds.validation_report.get("warnings", []),
            "preprocess_report": ds.preprocess_report,
        },
        "analysis": {"id": a.id, "created_at": a.created_at.isoformat(), "config": a.config, "summary": a.summary},
        "anomalies": [
            {**r, "start_time": r["start_time"].isoformat(), "end_time": r["end_time"].isoformat()} for r in anomalies
        ],
        "investigations": invs,
        "evaluation": evaluation,
        "limitations": LIMITATIONS,
    }


def _tbl(data, col_widths=None, header=True):
    t = Table(data, colWidths=col_widths, repeatRows=1 if header else 0)
    style = [
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#9aa7b8")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f2f5f9")]),
    ]
    if header:
        style += [("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#12304f")), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                  ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold")]
    t.setStyle(TableStyle(style))
    return t


def build_pdf(data: dict) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm, bottomMargin=16 * mm,
                            title="Spacecraft Telemetry Anomaly Investigation Report")
    ss = getSampleStyleSheet()
    h1 = ParagraphStyle("h1", parent=ss["Heading1"], textColor=colors.HexColor("#12304f"), fontSize=17)
    h2 = ParagraphStyle("h2", parent=ss["Heading2"], textColor=colors.HexColor("#1b5e8a"), fontSize=12, spaceBefore=10)
    body = ParagraphStyle("b", parent=ss["BodyText"], fontSize=9, leading=12)
    small = ParagraphStyle("s", parent=body, fontSize=8, textColor=colors.HexColor("#444444"))
    P = lambda text, style=body: Paragraph(escape(str(text)), style)  # noqa: E731

    ds, an = data["dataset"], data["analysis"]
    s, cfg = an["summary"], an["config"]
    story = [
        P("Spacecraft Telemetry Anomaly Investigation Report", h1),
        P(f"Generated {data['generated_at']}  |  Analysis #{an['id']}  |  Team 289, Saveetha Engineering College", small),
        Spacer(1, 6),
        P("1. Dataset information", h2),
        _tbl([
            ["Field", "Value"],
            ["Name", ds["name"]],
            ["Source", "Simulated (synthetic)" if ds["source"] == "simulated" else "Uploaded CSV"],
            ["Records", ds["records"]],
            ["Channels", ", ".join(ds["channels"])],
            ["Time range", f"{ds['time_start']}  to  {ds['time_end']}"],
        ], [40 * mm, 130 * mm]),
    ]
    if ds["validation_warnings"]:
        story += [Spacer(1, 3)] + [P(f"Validation note: {w}", small) for w in ds["validation_warnings"]]
    pp = ds.get("preprocess_report")
    if pp:
        story += [
            P("2. Preprocessing summary", h2),
            _tbl([
                ["Item", "Value"],
                ["Rows in / out", f"{pp['rows_input']} / {pp['rows_output']}"],
                ["Duplicate timestamps removed", pp["duplicate_timestamps_removed"]],
                ["Missing values filled", sum(pp["missing_filled"].values())],
                ["Rows dropped (gap too long)", pp["rows_dropped_unfillable"]],
                ["Median sampling interval (s)", pp["median_interval_seconds"]],
            ], [70 * mm, 100 * mm]),
        ]
    story += [
        P("3. Model configuration", h2),
        _tbl([["Parameter", "Value"]] + [[k, ", ".join(v) if isinstance(v, list) else ("all" if v is None else v)] for k, v in cfg.items()],
             [70 * mm, 100 * mm]),
        P("Model: Isolation Forest (Scikit-learn) on standardised values, first differences and rolling standard deviations.", small),
        P("4. Detection summary", h2),
        _tbl([
            ["Metric", "Value"],
            ["Total records", s["n_records"]],
            ["Normal records", s["n_normal_records"]],
            ["Anomalous records", s["n_anomalous_records"]],
            ["Anomaly percentage", f"{s['anomaly_percentage']:.2f}%"],
            ["Anomaly intervals", s["n_intervals"]],
            ["Severity (Low/Medium/High/Critical)", " / ".join(str(s["severity_counts"][k]) for k in ("Low", "Medium", "High", "Critical"))],
            ["Score threshold", f"{s['threshold']:.4f}"],
        ], [70 * mm, 100 * mm]),
        P("5. Detected anomaly intervals", h2),
    ]
    rows = [["ID", "Start", "End", "Points", "Peak score", "Severity", "Top candidate"]]
    for r in data["anomalies"][:30]:
        top = r.get("top_candidate") or {}
        rows.append([r["id"], r["start_time"].replace("T", " "), r["end_time"].replace("T", " "), r["n_points"],
                     f"{r['peak_score']:.3f}", r["severity"], top.get("channel", "-")])
    if len(rows) == 1:
        story.append(P("No anomaly intervals were detected with this configuration."))
    else:
        story.append(_tbl(rows, [10 * mm, 36 * mm, 36 * mm, 14 * mm, 22 * mm, 20 * mm, 32 * mm]))
        if len(data["anomalies"]) > 30:
            story.append(P(f"Showing 30 of {len(data['anomalies'])} intervals. Use the CSV export for the full list.", small))

    story.append(P("6. Root-cause candidate ranking", h2))
    story.append(P("Candidates are ranked by a relative evidence index within each anomaly. They are statistical associations, "
                   "not proven root causes.", small))
    for inv in data["investigations"][:10]:
        story.append(Spacer(1, 4))
        story.append(P(f"Anomaly #{inv['anomaly_id']}  ({inv['start_time'].replace('T', ' ')} to {inv['end_time'].replace('T', ' ')}, {inv['severity']})", body))
        crow = [["Rank", "Channel", "Evidence", "Deviation (sigma)", "Lead (samples)", "Score drop"]]
        for c in inv["candidates"]:
            lead = c["onset_lead_samples"]
            crow.append([c["rank"], c["channel"], f"{c['evidence_score']:.2f}", f"{c['deviation_sigma']:+.1f}",
                         "-" if lead is None else lead, f"{c['score_drop_fraction'] * 100:.0f}%"])
        story.append(_tbl(crow, [14 * mm, 36 * mm, 24 * mm, 32 * mm, 30 * mm, 26 * mm]))
    if len(data["investigations"]) > 10:
        story.append(P(f"Showing 10 of {len(data['investigations'])} investigations.", small))

    ev = data["evaluation"]
    if ev.get("available"):
        pm, em = ev["detection"]["point_level"], ev["detection"]["event_level"]
        story += [
            P("7. Evaluation against synthetic ground truth", h2),
            P(ev["note"], small),
            _tbl([
                ["Metric (held-out records)", "Value"],
                ["Precision / Recall / F1 (point level)", f"{pm['precision']:.3f} / {pm['recall']:.3f} / {pm['f1']:.3f}"],
                ["False-positive rate", f"{pm['false_positive_rate']:.3f}"],
                ["True events detected", f"{em['true_events_detected']} of {em['true_events']}"],
                ["Detected intervals matching truth", f"{em['detected_events_matching_truth']} of {em['detected_events']}"],
            ], [90 * mm, 80 * mm]),
        ]
    story.append(P("8. Limitations", h2))
    for lim in data["limitations"]:
        story.append(P("- " + lim))
    doc.build(story)
    return buf.getvalue()
