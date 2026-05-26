import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { Navigate, useSearchParams } from 'react-router-dom';
import TableAnalysesLaboratoireV2 from '../components/Tables/TableAnalysesLaboratoireV2';
import TableAtmMeroxPreFlashV2 from '../components/Tables/TableAtmMeroxPreFlashV2';
import TableGazV2 from '../components/Tables/TableGazV2';
import TableMouvementDesBacsV2 from '../components/Tables/TableMouvementDesBacsV2';
import TableProductionValeurElectriciteV2 from '../components/Tables/TableProductionValeurElectriciteV2';
import TableReformateurCatalytiqueV2 from '../components/Tables/TableReformateurCatalytiqueV2';
import TableCompresseurK245V2 from '../components/Tables/TableCompresseurK245V2';
import TableCompresseurK244V2 from '../components/Tables/TableCompresseurK244V2';
import { createInitialAnalysesData, type AnalyseRow } from '../data/analysesLaboratoire';
import { createInitialReformateurData, type HourRow } from '../data/reformateur';
import { createInitialProductionData, type HourRow as ProductionHourRow } from '../data/production';
import { createInitialAtmMeroxData, type HourRow as AtmMeroxHourRow } from '../data/atmMeroxPreFlash';
import { createInitialCompresseurK245Data, type HourRow as CompresseurK245HourRow } from '../data/compresseurK245';
import { createInitialCompresseurK244Data, type HourRow as CompresseurK244HourRow } from '../data/compresseurK244';
import { createInitialGazData, type HourRow as GazHourRow } from '../data/gaz';
import { fetchAnalysesByDate, saveAnalysesBulk } from '../api/analysesLaboratoire';
import { fetchReformateurByDate, saveReformateurBulk } from '../api/reformateur';
import { fetchProductionByDate, saveProductionBulk } from '../api/production';
import { fetchAtmMeroxByDate, saveAtmMeroxBulk } from '../api/atmMerox';
import { fetchCompresseurK245ByDate, saveCompresseurK245Bulk } from '../api/compresseurK245';
import { fetchCompresseurK244ByDate, saveCompresseurK244Bulk } from '../api/compresseurK244';
import { fetchGazByDate, saveGazBulk } from '../api/gaz';
import {
  createInitialMouvementBacsData,
  MOUVEMENT_BACS_HOURS,
  MOUVEMENT_BACS_PRODUCTS,
  type HourRowWithBacs,
} from '../data/mouvementDesBacs';
import {
  fetchMouvementBacsByDate,
  saveMouvementBacsBulk,
} from '../api/mouvementDesBacs';
import { useRenommage } from '../context/RenommageContext';
import { cacheKey, getCached, setCached, invalidateCacheByPrefix } from '../utils/fetchCache';

const TABLEAU_FILTER_OPTIONS = [
  'Analyses du laboratoire',
  'Réformateur catalytique',
  'Production',
  'Gaz',
  'Mouvement des bacs',
  'Atm/merox & pré flash',
  'Compresseur K 245',
  'Compresseur K 244',
] as const;

const AnalysesLaboratoire = () => {
  const { getFeuilleTitle } = useRenommage();
  const [searchParams] = useSearchParams();
  // La vue "Tout" (tous les tableaux empilés) a été retirée.
  // On redirige vers la page principale "Analyses du laboratoire".
  if (searchParams.get('tableau') === 'Tout') {
    return <Navigate to="/tableaux?tableau=Analyses%20du%20laboratoire" replace />;
  }
  const [data, setData] = useState<AnalyseRow[]>(() => createInitialAnalysesData());
  const tableauFromUrl = searchParams.get('tableau');
  const initialTableau = tableauFromUrl && TABLEAU_FILTER_OPTIONS.includes(tableauFromUrl as (typeof TABLEAU_FILTER_OPTIONS)[number])
    ? tableauFromUrl
    : TABLEAU_FILTER_OPTIONS[0];
  const [selectedTableau, setSelectedTableau] = useState<string>(initialTableau);
  const [selectedDate, setSelectedDate] = useState<string>(() => new Date().toISOString().slice(0, 10));
  const [loadingAnalyses, setLoadingAnalyses] = useState(false);
  const [reformateurData, setReformateurData] = useState<HourRow[]>(() => createInitialReformateurData());
  const [loadingReformateur, setLoadingReformateur] = useState(false);
  const [productionData, setProductionData] = useState<ProductionHourRow[]>(() => createInitialProductionData());
  const [loadingProduction, setLoadingProduction] = useState(false);
  const [atmMeroxData, setAtmMeroxData] = useState<AtmMeroxHourRow[]>(() => createInitialAtmMeroxData());
  const [loadingAtmMerox, setLoadingAtmMerox] = useState(false);
  const [compresseurK245Data, setCompresseurK245Data] = useState<CompresseurK245HourRow[]>(() => createInitialCompresseurK245Data());
  const [loadingCompresseurK245, setLoadingCompresseurK245] = useState(false);
  const [compresseurK244Data, setCompresseurK244Data] = useState<CompresseurK244HourRow[]>(() => createInitialCompresseurK244Data());
  const [loadingCompresseurK244, setLoadingCompresseurK244] = useState(false);
  const [gazData, setGazData] = useState<GazHourRow[]>(() => createInitialGazData());
  const [loadingGaz, setLoadingGaz] = useState(false);
  const [mouvementBacsData, setMouvementBacsData] = useState<HourRowWithBacs[]>(() =>
    createInitialMouvementBacsData().map((r) => ({ ...r, bacs: {} }))
  );
  const [mouvementBacsBacs, setMouvementBacsBacs] = useState<Record<string, string>>({});
  const [loadingMouvementBacs, setLoadingMouvementBacs] = useState(false);

  // Synchroniser l'URL avec le tableau sélectionné (arrivée depuis le menu navbar)
  useEffect(() => {
    if (tableauFromUrl && TABLEAU_FILTER_OPTIONS.includes(tableauFromUrl as (typeof TABLEAU_FILTER_OPTIONS)[number])) {
      setSelectedTableau(tableauFromUrl);
    }
  }, [tableauFromUrl]);

  // Charger les données du backend pour « Analyses du laboratoire »
  const isAnalysesLabo = selectedTableau === TABLEAU_FILTER_OPTIONS[0];
  const [analysesDataIsDirty, setAnalysesDataIsDirty] = useState(false);
  const lastSavedAnalysesRef = useRef<AnalyseRow[]>([]);
  useEffect(() => {
    if (!isAnalysesLabo) return;
    const _cached = getCached<AnalyseRow[]>(cacheKey('analyses', 'day', selectedDate));
    if (_cached !== null) {
      const initialData = _cached.length > 0 ? _cached : createInitialAnalysesData();
      setData(initialData); lastSavedAnalysesRef.current = initialData; setAnalysesDataIsDirty(false); setLoadingAnalyses(false);
      return;
    }
    let cancelled = false;
    setLoadingAnalyses(true);
    fetchAnalysesByDate(selectedDate)
      .then((rows) => {
        setCached(cacheKey('analyses', 'day', selectedDate), rows);
        if (!cancelled) {
          const initialData = rows.length > 0 ? rows : createInitialAnalysesData();
          setData(initialData);
          lastSavedAnalysesRef.current = initialData;
          setAnalysesDataIsDirty(false);
        }
      })
      .catch(() => {
        if (!cancelled) {
          const initialData = createInitialAnalysesData();
          setData(initialData);
          lastSavedAnalysesRef.current = initialData;
          setAnalysesDataIsDirty(false);
        }
      })
      .finally(() => {
        if (!cancelled) setLoadingAnalyses(false);
      });
    return () => { cancelled = true; };
  }, [isAnalysesLabo, selectedDate]);

  // Polling silencieux toutes les 60s : récupère les saisies SAP tardives
  // sans interrompre l'utilisateur. Skip si une édition locale est en cours
  // (sinon on écraserait les modifications non sauvegardées).
  const analysesDirtyRef = useRef(analysesDataIsDirty);
  useEffect(() => { analysesDirtyRef.current = analysesDataIsDirty; }, [analysesDataIsDirty]);
  useEffect(() => {
    if (!isAnalysesLabo) return;
    const id = window.setInterval(() => {
      if (analysesDirtyRef.current) return;
      fetchAnalysesByDate(selectedDate)
        .then((rows) => {
          setCached(cacheKey('analyses', 'day', selectedDate), rows);
          const fresh = rows.length > 0 ? rows : createInitialAnalysesData();
          if (JSON.stringify(fresh) === JSON.stringify(lastSavedAnalysesRef.current)) return;
          setData(fresh);
          lastSavedAnalysesRef.current = fresh;
        })
        .catch(() => {});
    }, 60_000);
    return () => window.clearInterval(id);
  }, [isAnalysesLabo, selectedDate]);

  // Charger les données du backend pour « Réformateur catalytique »
  const isReformateurTableau = selectedTableau === 'Réformateur catalytique';
  const [reformateurDataIsDirty, setReformateurDataIsDirty] = useState(false);
  const lastSavedReformateurRef = useRef<HourRow[]>([]);
  useEffect(() => {
    if (!isReformateurTableau) return;
    const _cached = getCached<HourRow[]>(cacheKey('reformateur', 'day', selectedDate));
    if (_cached !== null) {
      const initialData = _cached.length > 0 ? _cached : createInitialReformateurData();
      setReformateurData(initialData); lastSavedReformateurRef.current = initialData; setReformateurDataIsDirty(false); setLoadingReformateur(false);
      return;
    }
    let cancelled = false;
    setLoadingReformateur(true);
    fetchReformateurByDate(selectedDate)
      .then((rows) => {
        setCached(cacheKey('reformateur', 'day', selectedDate), rows);
        if (!cancelled) {
          const initialData = rows.length > 0 ? rows : createInitialReformateurData();
          setReformateurData(initialData);
          lastSavedReformateurRef.current = initialData;
          setReformateurDataIsDirty(false);
        }
      })
      .catch(() => {
        if (!cancelled) {
          const initialData = createInitialReformateurData();
          setReformateurData(initialData);
          lastSavedReformateurRef.current = initialData;
          setReformateurDataIsDirty(false);
        }
      })
      .finally(() => {
        if (!cancelled) setLoadingReformateur(false);
      });
    return () => { cancelled = true; };
  }, [isReformateurTableau, selectedDate]);

  // Charger les données du backend pour « Production »
  const isProductionTableau = selectedTableau === 'Production';
  const [productionDataIsDirty, setProductionDataIsDirty] = useState(false);
  const lastSavedProductionRef = useRef<ProductionHourRow[]>([]);
  useEffect(() => {
    if (!isProductionTableau) return;
    const _cached = getCached<ProductionHourRow[]>(cacheKey('production', 'day', selectedDate));
    if (_cached !== null) {
      const initialData = _cached.length > 0 ? _cached : createInitialProductionData();
      setProductionData(initialData); lastSavedProductionRef.current = initialData; setProductionDataIsDirty(false); setLoadingProduction(false);
      return;
    }
    let cancelled = false;
    setLoadingProduction(true);
    fetchProductionByDate(selectedDate)
      .then((rows) => {
        setCached(cacheKey('production', 'day', selectedDate), rows);
        if (!cancelled) {
          const initialData = rows.length > 0 ? rows : createInitialProductionData();
          setProductionData(initialData);
          lastSavedProductionRef.current = initialData;
          setProductionDataIsDirty(false);
        }
      })
      .catch(() => {
        if (!cancelled) {
          const initialData = createInitialProductionData();
          setProductionData(initialData);
          lastSavedProductionRef.current = initialData;
          setProductionDataIsDirty(false);
        }
      })
      .finally(() => {
        if (!cancelled) setLoadingProduction(false);
      });
    return () => { cancelled = true; };
  }, [isProductionTableau, selectedDate]);

  // Charger les données du backend pour « Atm/merox & pré flash »
  const isAtmMeroxTableau = selectedTableau === 'Atm/merox & pré flash';
  const [atmMeroxDataIsDirty, setAtmMeroxDataIsDirty] = useState(false);
  const lastSavedAtmMeroxRef = useRef<AtmMeroxHourRow[]>([]);
  useEffect(() => {
    if (!isAtmMeroxTableau) return;
    const _cached = getCached<AtmMeroxHourRow[]>(cacheKey('atm-merox-pre-flash', 'day', selectedDate));
    if (_cached !== null) {
      const initialData = _cached.length > 0 ? _cached : createInitialAtmMeroxData();
      setAtmMeroxData(initialData); lastSavedAtmMeroxRef.current = initialData; setAtmMeroxDataIsDirty(false); setLoadingAtmMerox(false);
      return;
    }
    let cancelled = false;
    setLoadingAtmMerox(true);
    fetchAtmMeroxByDate(selectedDate)
      .then((rows) => {
        setCached(cacheKey('atm-merox-pre-flash', 'day', selectedDate), rows);
        if (!cancelled) {
          const initialData = rows.length > 0 ? rows : createInitialAtmMeroxData();
          setAtmMeroxData(initialData);
          lastSavedAtmMeroxRef.current = initialData;
          setAtmMeroxDataIsDirty(false);
        }
      })
      .catch(() => {
        if (!cancelled) {
          const initialData = createInitialAtmMeroxData();
          setAtmMeroxData(initialData);
          lastSavedAtmMeroxRef.current = initialData;
          setAtmMeroxDataIsDirty(false);
        }
      })
      .finally(() => {
        if (!cancelled) setLoadingAtmMerox(false);
      });
    return () => { cancelled = true; };
  }, [isAtmMeroxTableau, selectedDate]);

  // Charger les données du backend pour « Compresseur K 245 »
  const isCompresseurK245Tableau = selectedTableau === 'Compresseur K 245';
  const [compresseurK245DataIsDirty, setCompresseurK245DataIsDirty] = useState(false);
  const lastSavedCompresseurK245Ref = useRef<CompresseurK245HourRow[]>([]);
  useEffect(() => {
    if (!isCompresseurK245Tableau) return;
    const _cached = getCached<CompresseurK245HourRow[]>(cacheKey('compresseur-k245', 'day', selectedDate));
    if (_cached !== null) {
      const initialData = _cached.length > 0 ? _cached : createInitialCompresseurK245Data();
      setCompresseurK245Data(initialData); lastSavedCompresseurK245Ref.current = initialData; setCompresseurK245DataIsDirty(false); setLoadingCompresseurK245(false);
      return;
    }
    let cancelled = false;
    setLoadingCompresseurK245(true);
    fetchCompresseurK245ByDate(selectedDate)
      .then((rows) => {
        setCached(cacheKey('compresseur-k245', 'day', selectedDate), rows);
        if (!cancelled) {
          const initialData = rows.length > 0 ? rows : createInitialCompresseurK245Data();
          setCompresseurK245Data(initialData);
          lastSavedCompresseurK245Ref.current = initialData;
          setCompresseurK245DataIsDirty(false);
        }
      })
      .catch(() => {
        if (!cancelled) {
          const initialData = createInitialCompresseurK245Data();
          setCompresseurK245Data(initialData);
          lastSavedCompresseurK245Ref.current = initialData;
          setCompresseurK245DataIsDirty(false);
        }
      })
      .finally(() => {
        if (!cancelled) setLoadingCompresseurK245(false);
      });
    return () => { cancelled = true; };
  }, [isCompresseurK245Tableau, selectedDate]);

  // Charger les données du backend pour « Compresseur K 244 »
  const isCompresseurK244Tableau = selectedTableau === 'Compresseur K 244';
  const [compresseurK244DataIsDirty, setCompresseurK244DataIsDirty] = useState(false);
  const lastSavedCompresseurK244Ref = useRef<CompresseurK244HourRow[]>([]);
  useEffect(() => {
    if (!isCompresseurK244Tableau) return;
    const _cached = getCached<CompresseurK244HourRow[]>(cacheKey('compresseur-k244', 'day', selectedDate));
    if (_cached !== null) {
      const initialData = _cached.length > 0 ? _cached : createInitialCompresseurK244Data();
      setCompresseurK244Data(initialData); lastSavedCompresseurK244Ref.current = initialData; setCompresseurK244DataIsDirty(false); setLoadingCompresseurK244(false);
      return;
    }
    let cancelled = false;
    setLoadingCompresseurK244(true);
    fetchCompresseurK244ByDate(selectedDate)
      .then((rows) => {
        setCached(cacheKey('compresseur-k244', 'day', selectedDate), rows);
        if (!cancelled) {
          const initialData = rows.length > 0 ? rows : createInitialCompresseurK244Data();
          setCompresseurK244Data(initialData);
          lastSavedCompresseurK244Ref.current = initialData;
          setCompresseurK244DataIsDirty(false);
        }
      })
      .catch(() => {
        if (!cancelled) {
          const initialData = createInitialCompresseurK244Data();
          setCompresseurK244Data(initialData);
          lastSavedCompresseurK244Ref.current = initialData;
          setCompresseurK244DataIsDirty(false);
        }
      })
      .finally(() => {
        if (!cancelled) setLoadingCompresseurK244(false);
      });
    return () => { cancelled = true; };
  }, [isCompresseurK244Tableau, selectedDate]);

  // Charger les données du backend pour « Gaz »
  const isGazTableau = selectedTableau === 'Gaz';
  const [gazDataIsDirty, setGazDataIsDirty] = useState(false);
  const lastSavedGazRef = useRef<GazHourRow[]>([]);
  useEffect(() => {
    if (!isGazTableau) return;
    const _cached = getCached<GazHourRow[]>(cacheKey('gaz', 'day', selectedDate));
    if (_cached !== null) {
      const initialData = _cached.length > 0 ? _cached : createInitialGazData();
      setGazData(initialData); lastSavedGazRef.current = initialData; setGazDataIsDirty(false); setLoadingGaz(false);
      return;
    }
    let cancelled = false;
    setLoadingGaz(true);
    fetchGazByDate(selectedDate)
      .then((rows) => {
        setCached(cacheKey('gaz', 'day', selectedDate), rows);
        if (!cancelled) {
          const initialData = rows.length > 0 ? rows : createInitialGazData();
          setGazData(initialData);
          lastSavedGazRef.current = initialData;
          setGazDataIsDirty(false);
        }
      })
      .catch(() => {
        if (!cancelled) {
          const initialData = createInitialGazData();
          setGazData(initialData);
          lastSavedGazRef.current = initialData;
          setGazDataIsDirty(false);
        }
      })
      .finally(() => {
        if (!cancelled) setLoadingGaz(false);
      });
    return () => { cancelled = true; };
  }, [isGazTableau, selectedDate]);

  // Charger les données du backend pour « Mouvement des bacs »
  const isMouvementDesBacsTableau = selectedTableau === 'Mouvement des bacs';
  const [mouvementBacsDataIsDirty, setMouvementBacsDataIsDirty] = useState(false);
  const lastSavedMouvementBacsRef = useRef<HourRowWithBacs[]>([]);
  useEffect(() => {
    if (!isMouvementDesBacsTableau) return;
    const _cached = getCached<HourRowWithBacs[]>(cacheKey('mouvement-des-bacs', 'day', selectedDate));
    if (_cached !== null) {
      const initialData = _cached.length > 0 ? _cached : createInitialMouvementBacsData().map((r) => ({ ...r, bacs: {} }));
      setMouvementBacsData(initialData); lastSavedMouvementBacsRef.current = initialData; setMouvementBacsDataIsDirty(false);
      setMouvementBacsBacs(initialData[0]?.bacs ?? {}); setLoadingMouvementBacs(false);
      return;
    }
    let cancelled = false;
    setLoadingMouvementBacs(true);
    fetchMouvementBacsByDate(selectedDate)
      .then((rows) => {
        setCached(cacheKey('mouvement-des-bacs', 'day', selectedDate), rows);
        if (!cancelled) {
          const initialData = rows.length > 0 ? rows : createInitialMouvementBacsData().map((r) => ({ ...r, bacs: {} }));
          setMouvementBacsData(initialData);
          lastSavedMouvementBacsRef.current = initialData;
          setMouvementBacsDataIsDirty(false);
          const firstBacs = initialData[0]?.bacs ?? {};
          setMouvementBacsBacs(firstBacs);
        }
      })
      .catch(() => {
        if (!cancelled) {
          const initialData = createInitialMouvementBacsData().map((r) => ({ ...r, bacs: {} }));
          setMouvementBacsData(initialData);
          lastSavedMouvementBacsRef.current = initialData;
          setMouvementBacsDataIsDirty(false);
          setMouvementBacsBacs({});
        }
      })
      .finally(() => {
        if (!cancelled) setLoadingMouvementBacs(false);
      });
    return () => { cancelled = true; };
  }, [isMouvementDesBacsTableau, selectedDate]);

  const [savingAnalyses, setSavingAnalyses] = useState(false);
  const handleAnalysesDataChange = useCallback((newData: AnalyseRow[]) => {
    setData(newData);
    setAnalysesDataIsDirty(true);
  }, []);
  const handleAnalysesValidate = useCallback(() => {
    if (!isAnalysesLabo) return;
    setSavingAnalyses(true);
    saveAnalysesBulk(selectedDate, data)
      .then(() => {
        invalidateCacheByPrefix(cacheKey('analyses', 'day', selectedDate));
        lastSavedAnalysesRef.current = data;
        setAnalysesDataIsDirty(false);
      })
      .finally(() => setSavingAnalyses(false));
  }, [isAnalysesLabo, selectedDate, data]);

  const [savingReformateur, setSavingReformateur] = useState(false);
  const handleReformateurDataChange = useCallback((newData: HourRow[]) => {
    setReformateurData(newData);
    setReformateurDataIsDirty(true);
  }, []);
  const handleReformateurValidate = useCallback(() => {
    if (!isReformateurTableau) return;
    setSavingReformateur(true);
    saveReformateurBulk(selectedDate, reformateurData)
      .then(() => {
        invalidateCacheByPrefix(cacheKey('reformateur', 'day', selectedDate));
        lastSavedReformateurRef.current = reformateurData;
        setReformateurDataIsDirty(false);
      })
      .finally(() => setSavingReformateur(false));
  }, [isReformateurTableau, selectedDate, reformateurData]);

  const [savingProduction, setSavingProduction] = useState(false);
  const handleProductionDataChange = useCallback((newData: ProductionHourRow[]) => {
    setProductionData(newData);
    setProductionDataIsDirty(true);
  }, []);
  const handleProductionValidate = useCallback(() => {
    if (!isProductionTableau) return;
    setSavingProduction(true);
    saveProductionBulk(selectedDate, productionData)
      .then(() => {
        invalidateCacheByPrefix(cacheKey('production', 'day', selectedDate));
        lastSavedProductionRef.current = productionData;
        setProductionDataIsDirty(false);
      })
      .finally(() => setSavingProduction(false));
  }, [isProductionTableau, selectedDate, productionData]);

  const [savingAtmMerox, setSavingAtmMerox] = useState(false);
  const handleAtmMeroxDataChange = useCallback((newData: AtmMeroxHourRow[]) => {
    setAtmMeroxData(newData);
    setAtmMeroxDataIsDirty(true);
  }, []);
  const handleAtmMeroxValidate = useCallback(() => {
    if (!isAtmMeroxTableau) return;
    setSavingAtmMerox(true);
    saveAtmMeroxBulk(selectedDate, atmMeroxData)
      .then(() => {
        invalidateCacheByPrefix(cacheKey('atm-merox-pre-flash', 'day', selectedDate));
        lastSavedAtmMeroxRef.current = atmMeroxData;
        setAtmMeroxDataIsDirty(false);
      })
      .finally(() => setSavingAtmMerox(false));
  }, [isAtmMeroxTableau, selectedDate, atmMeroxData]);

  const [savingCompresseurK245, setSavingCompresseurK245] = useState(false);
  const handleCompresseurK245DataChange = useCallback((newData: CompresseurK245HourRow[]) => {
    setCompresseurK245Data(newData);
    setCompresseurK245DataIsDirty(true);
  }, []);
  const handleCompresseurK245Validate = useCallback(() => {
    if (!isCompresseurK245Tableau) return;
    setSavingCompresseurK245(true);
    saveCompresseurK245Bulk(selectedDate, compresseurK245Data)
      .then(() => {
        invalidateCacheByPrefix(cacheKey('compresseur-k245', 'day', selectedDate));
        lastSavedCompresseurK245Ref.current = compresseurK245Data;
        setCompresseurK245DataIsDirty(false);
      })
      .finally(() => setSavingCompresseurK245(false));
  }, [isCompresseurK245Tableau, selectedDate, compresseurK245Data]);

  const [savingCompresseurK244, setSavingCompresseurK244] = useState(false);
  const handleCompresseurK244DataChange = useCallback((newData: CompresseurK244HourRow[]) => {
    setCompresseurK244Data(newData);
    setCompresseurK244DataIsDirty(true);
  }, []);
  const handleCompresseurK244Validate = useCallback(() => {
    if (!isCompresseurK244Tableau) return;
    setSavingCompresseurK244(true);
    saveCompresseurK244Bulk(selectedDate, compresseurK244Data)
      .then(() => {
        invalidateCacheByPrefix(cacheKey('compresseur-k244', 'day', selectedDate));
        lastSavedCompresseurK244Ref.current = compresseurK244Data;
        setCompresseurK244DataIsDirty(false);
      })
      .finally(() => setSavingCompresseurK244(false));
  }, [isCompresseurK244Tableau, selectedDate, compresseurK244Data]);

  const [savingGaz, setSavingGaz] = useState(false);
  const handleGazDataChange = useCallback((newData: GazHourRow[]) => {
    setGazData(newData);
    setGazDataIsDirty(true);
  }, []);
  const handleGazValidate = useCallback(() => {
    if (!isGazTableau) return;
    setSavingGaz(true);
    saveGazBulk(selectedDate, gazData)
      .then(() => {
        invalidateCacheByPrefix(cacheKey('gaz', 'day', selectedDate));
        lastSavedGazRef.current = gazData;
        setGazDataIsDirty(false);
      })
      .finally(() => setSavingGaz(false));
  }, [isGazTableau, selectedDate, gazData]);

  const [savingMouvementBacs, setSavingMouvementBacs] = useState(false);
  const handleMouvementBacsDataChange = useCallback(
    (newTableData: Record<string, Record<string, string>>, newBacs: Record<string, string>) => {
      setMouvementBacsBacs(newBacs);
      const rows: HourRowWithBacs[] = MOUVEMENT_BACS_HOURS.map((hour) => ({
        hour,
        values: { ...Object.fromEntries(MOUVEMENT_BACS_PRODUCTS.map((p) => [p, ''])), ...(newTableData[hour] ?? {}) },
        bacs: newBacs,
      }));
      setMouvementBacsData(rows);
      setMouvementBacsDataIsDirty(true);
    },
    []
  );
  const handleMouvementBacsValidate = useCallback(() => {
    if (!isMouvementDesBacsTableau) return;
    setSavingMouvementBacs(true);
    const rowsToSave = mouvementBacsData.map((r) => ({ ...r, bacs: mouvementBacsBacs }));
    saveMouvementBacsBulk(selectedDate, rowsToSave)
      .then((updated) => {
        invalidateCacheByPrefix(cacheKey('mouvement-des-bacs', 'day', selectedDate));
        lastSavedMouvementBacsRef.current = updated;
        setMouvementBacsData(updated);
        setMouvementBacsBacs(updated[0]?.bacs ?? {});
        setMouvementBacsDataIsDirty(false);
      })
      .finally(() => setSavingMouvementBacs(false));
  }, [isMouvementDesBacsTableau, selectedDate, mouvementBacsData, mouvementBacsBacs]);

  const mouvementBacsTableData = useMemo(() => {
    const t: Record<string, Record<string, string>> = {};
    mouvementBacsData.forEach((r) => {
      t[r.hour] = { ...r.values };
    });
    return t;
  }, [mouvementBacsData]);

  const isReformateur = selectedTableau === 'Réformateur catalytique';
  const isMouvementDesBacs = selectedTableau === 'Mouvement des bacs';
  const isProduction = selectedTableau === 'Production';
  const isGaz = selectedTableau === 'Gaz';
  const isCompresseurK245 = selectedTableau === 'Compresseur K 245';
  const isCompresseurK244 = selectedTableau === 'Compresseur K 244';
  const isAtmMeroxPreFlash = selectedTableau === 'Atm/merox & pré flash';



  if (isGaz) {
    return (
      <div className="flex min-h-0 flex-1 flex-col overflow-hidden pt-6">
        <TableGazV2
          data={gazData}
          onDataChange={handleGazDataChange}
          selectedDate={selectedDate}
          onDateChange={setSelectedDate}
          loading={loadingGaz}
          onValidate={handleGazValidate}
          saving={savingGaz}
          showValidateButton={gazDataIsDirty}
          lastSavedData={lastSavedGazRef.current}
          sectionTitle={`Tableau — ${getFeuilleTitle('gaz')}`}
        />
      </div>
    );
  }

  if (isAnalysesLabo) {
    return (
      <div className="flex min-h-0 flex-1 flex-col overflow-hidden pt-6">
        <TableAnalysesLaboratoireV2
          data={data}
          onDataChange={handleAnalysesDataChange}
          selectedDate={selectedDate}
          onDateChange={setSelectedDate}
          loading={loadingAnalyses}
          onValidate={handleAnalysesValidate}
          saving={savingAnalyses}
          showValidateButton={analysesDataIsDirty}
          lastSavedData={lastSavedAnalysesRef.current}
          sectionTitle={`Tableau — ${getFeuilleTitle('analyses-laboratoire')}`}
        />
      </div>
    );
  }

  if (isReformateur) {
    return (
      <div className="flex min-h-0 flex-1 flex-col overflow-hidden pt-6">
        <TableReformateurCatalytiqueV2
          data={reformateurData}
          onDataChange={handleReformateurDataChange}
          selectedDate={selectedDate}
          onDateChange={setSelectedDate}
          loading={loadingReformateur}
          onValidate={handleReformateurValidate}
          saving={savingReformateur}
          showValidateButton={reformateurDataIsDirty}
          lastSavedData={lastSavedReformateurRef.current}
          sectionTitle={`Tableau — ${getFeuilleTitle('reformateur-catalytique')}`}
        />
      </div>
    );
  }

  if (isMouvementDesBacs) {
    return (
      <div className="flex min-h-0 flex-1 flex-col overflow-hidden pt-6">
        <TableMouvementDesBacsV2
          selectedDate={selectedDate}
          onDateChange={setSelectedDate}
          data={mouvementBacsTableData}
          onDataChange={handleMouvementBacsDataChange}
          bacTypeByProduct={mouvementBacsBacs}
          loading={loadingMouvementBacs}
          onValidate={handleMouvementBacsValidate}
          saving={savingMouvementBacs}
          showValidateButton={mouvementBacsDataIsDirty}
          lastSavedData={lastSavedMouvementBacsRef.current}
          sectionTitle={`Tableau — ${getFeuilleTitle('mouvement-des-bacs')}`}
        />
      </div>
    );
  }

  if (isProduction) {
    return (
      <div className="flex min-h-0 flex-1 flex-col overflow-hidden pt-6">
        <TableProductionValeurElectriciteV2
          data={productionData}
          onDataChange={handleProductionDataChange}
          selectedDate={selectedDate}
          onDateChange={setSelectedDate}
          loading={loadingProduction}
          onValidate={handleProductionValidate}
          saving={savingProduction}
          showValidateButton={productionDataIsDirty}
          lastSavedData={lastSavedProductionRef.current}
          sectionTitle={`Tableau — ${getFeuilleTitle('production-valeur-electricite')}`}
        />
      </div>
    );
  }

  if (isCompresseurK245) {
    return (
      <div className="flex min-h-0 flex-1 flex-col overflow-hidden pt-6">
        <TableCompresseurK245V2
          data={compresseurK245Data}
          onDataChange={handleCompresseurK245DataChange}
          selectedDate={selectedDate}
          onDateChange={setSelectedDate}
          loading={loadingCompresseurK245}
          onValidate={handleCompresseurK245Validate}
          saving={savingCompresseurK245}
          showValidateButton={compresseurK245DataIsDirty}
          lastSavedData={lastSavedCompresseurK245Ref.current}
          sectionTitle={`Tableau — ${getFeuilleTitle('compresseur-k245')}`}
        />
      </div>
    );
  }

  if (isCompresseurK244) {
    return (
      <div className="flex min-h-0 flex-1 flex-col overflow-hidden pt-6">
        <TableCompresseurK244V2
          data={compresseurK244Data}
          onDataChange={handleCompresseurK244DataChange}
          selectedDate={selectedDate}
          onDateChange={setSelectedDate}
          loading={loadingCompresseurK244}
          onValidate={handleCompresseurK244Validate}
          saving={savingCompresseurK244}
          showValidateButton={compresseurK244DataIsDirty}
          lastSavedData={lastSavedCompresseurK244Ref.current}
          sectionTitle={`Tableau — ${getFeuilleTitle('compresseur-k244')}`}
        />
      </div>
    );
  }

  if (isAtmMeroxPreFlash) {
    return (
      <div className="flex min-h-0 flex-1 flex-col overflow-hidden pt-6">
        <TableAtmMeroxPreFlashV2
          data={atmMeroxData}
          onDataChange={handleAtmMeroxDataChange}
          selectedDate={selectedDate}
          onDateChange={setSelectedDate}
          loading={loadingAtmMerox}
          onValidate={handleAtmMeroxValidate}
          saving={savingAtmMerox}
          showValidateButton={atmMeroxDataIsDirty}
          lastSavedData={lastSavedAtmMeroxRef.current}
          sectionTitle={`Tableau — ${getFeuilleTitle('atm-merox-preflash')}`}
        />
      </div>
    );
  }

  // Aucune branche n'a matché : ne devrait pas arriver puisque selectedTableau
  // est toujours dans TABLEAU_FILTER_OPTIONS et chaque cas a son `if` de retour.
  return null;
};

export default AnalysesLaboratoire;
