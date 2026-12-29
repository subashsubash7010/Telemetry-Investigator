import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { api } from "../services/api";

const AppContext = createContext(null);

export function AppProvider({ children }) {
  const [health, setHealth] = useState(null);
  const [healthError, setHealthError] = useState(null);
  const [datasets, setDatasets] = useState([]);
  const [analyses, setAnalyses] = useState([]);
  const [datasetId, setDatasetId] = useState(null);
  const [analysisId, setAnalysisId] = useState(null);
  const [range, setRange] = useState({ start: "", end: "" });
  const [initialising, setInitialising] = useState(true);
  const [loadError, setLoadError] = useState(null);

  const refreshHealth = useCallback(async () => {
    try {
      setHealth(await api.health());
      setHealthError(null);
    } catch (e) {
      setHealth(null);
      setHealthError(e.message);
    }
  }, []);

  const refreshAll = useCallback(async () => {
    try {
      const [ds, an] = await Promise.all([api.listDatasets(), api.listAnalyses()]);
      setDatasets(ds);
      setAnalyses(an);
      setLoadError(null);
      return { ds, an };
    } catch (e) {
      setLoadError(e.message);
      return { ds: [], an: [] };
    }
  }, []);

  useEffect(() => {
    (async () => {
      await refreshHealth();
      const { ds, an } = await refreshAll();
      if (ds.length) {
        const latestAnalysis = an[0];
        setDatasetId(latestAnalysis ? latestAnalysis.dataset_id : ds[0].id);
        setAnalysisId(latestAnalysis ? latestAnalysis.id : null);
      }
      setInitialising(false);
    })();
  }, [refreshHealth, refreshAll]);

  // keep selections valid when data change
  useEffect(() => {
    if (datasetId && !datasets.some((d) => d.id === datasetId)) setDatasetId(datasets[0]?.id ?? null);
  }, [datasets, datasetId]);

  const datasetAnalyses = useMemo(() => analyses.filter((a) => a.dataset_id === datasetId), [analyses, datasetId]);

  useEffect(() => {
    if (analysisId && !datasetAnalyses.some((a) => a.id === analysisId)) {
      setAnalysisId(datasetAnalyses[0]?.id ?? null);
    }
  }, [datasetAnalyses, analysisId]);

  const selectDataset = useCallback(
    (id) => {
      const next = id ? Number(id) : null;
      setDatasetId(next);
      const first = analyses.find((a) => a.dataset_id === next);
      setAnalysisId(first ? first.id : null);
      setRange({ start: "", end: "" });
    },
    [analyses]
  );

  const selectAnalysis = useCallback((id) => setAnalysisId(id ? Number(id) : null), []);

  const dataset = datasets.find((d) => d.id === datasetId) || null;
  const analysis = analyses.find((a) => a.id === analysisId) || null;

  const value = {
    health,
    healthError,
    datasets,
    analyses,
    datasetAnalyses,
    dataset,
    analysis,
    datasetId,
    analysisId,
    range,
    setRange,
    initialising,
    loadError,
    refreshAll,
    refreshHealth,
    selectDataset,
    selectAnalysis,
  };
  return <AppContext.Provider value={value}>{children}</AppContext.Provider>;
}

export function useApp() {
  const ctx = useContext(AppContext);
  if (!ctx) throw new Error("useApp must be used inside <AppProvider>");
  return ctx;
}
