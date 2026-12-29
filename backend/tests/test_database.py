from datetime import datetime

from sqlalchemy import inspect, select

from app.database import SessionLocal, engine
from app.models import Analysis, Anomaly, Dataset, Investigation


def test_tables_created(client):
    names = set(inspect(engine).get_table_names())
    assert {"datasets", "analyses", "anomalies", "investigations", "app_settings"} <= names


def test_crud_json_roundtrip_and_cascade(client):
    with SessionLocal() as db:
        ds = Dataset(name="x", source="upload", n_records=10, channels=["a", "b"], validation_report={"w": [1, 2]})
        db.add(ds)
        db.flush()
        an = Analysis(dataset_id=ds.id, config={"contamination": 0.02}, summary={"k": 1})
        db.add(an)
        db.flush()
        t = datetime(2025, 1, 1)
        row = Anomaly(analysis_id=an.id, start_index=1, end_index=5, start_time=t, end_time=t, n_points=5, n_flagged=4,
                      peak_score=0.7, mean_score=0.6, severity_index=0.3, severity="Medium")
        db.add(row)
        db.flush()
        db.add(Investigation(analysis_id=an.id, anomaly_id=row.id, candidates=[{"channel": "a"}], method={"m": 1}))
        db.commit()
        ds_id = ds.id

    with SessionLocal() as db:
        ds = db.get(Dataset, ds_id)
        assert ds.channels == ["a", "b"] and ds.validation_report == {"w": [1, 2]}
        inv = db.scalars(select(Investigation)).one()
        assert inv.candidates == [{"channel": "a"}]
        db.delete(ds)
        db.commit()
        assert db.scalars(select(Analysis)).all() == []
        assert db.scalars(select(Anomaly)).all() == []
        assert db.scalars(select(Investigation)).all() == []
