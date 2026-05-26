import React, { createContext, useCallback, useContext, useMemo, useState, useEffect } from 'react';
import { fetchTableSettings, saveTableSettings } from '../api/tableSettings';

const FEUILLE_ID = 'saisie-tous-visibility';
const SETTING_KEY = 'config';

export interface SaisieTousVisibilityState {
  hiddenFeuilles: string[];
  hiddenFields: Record<string, string[]>;
}

const DEFAULT_HIDDEN_FEUILLES = ['mouvement-des-bacs', 'analyses-laboratoire'];

const buildDefault = (): SaisieTousVisibilityState => ({
  hiddenFeuilles: DEFAULT_HIDDEN_FEUILLES,
  hiddenFields: {},
});

interface ContextValue {
  hiddenFeuilles: string[];
  hiddenFields: Record<string, string[]>;
  isFeuilleVisible: (feuilleId: string) => boolean;
  isFieldVisible: (feuilleId: string, fieldKey: string) => boolean;
  setHiddenFeuilles: (ids: string[]) => void;
  setHiddenFields: (feuilleId: string, fieldKeys: string[]) => void;
}

const SaisieTousVisibilityContext = createContext<ContextValue | null>(null);

export function SaisieTousVisibilityProvider({ children }: { children: React.ReactNode }) {
  const [state, setState] = useState<SaisieTousVisibilityState>(buildDefault);

  useEffect(() => {
    fetchTableSettings(FEUILLE_ID)
      .then((s) => {
        const remote = s[SETTING_KEY];
        if (remote && typeof remote === 'object') {
          const r = remote as SaisieTousVisibilityState;
          setState({
            hiddenFeuilles: Array.isArray(r.hiddenFeuilles) ? r.hiddenFeuilles : DEFAULT_HIDDEN_FEUILLES,
            hiddenFields: (r.hiddenFields && typeof r.hiddenFields === 'object') ? r.hiddenFields : {},
          });
        }
      })
      .catch(() => {});
  }, []);

  const setHiddenFeuilles = useCallback((ids: string[]) => {
    setState((prev) => {
      const next = { ...prev, hiddenFeuilles: ids };
      saveTableSettings(FEUILLE_ID, { [SETTING_KEY]: next }).catch(() => {});
      return next;
    });
  }, []);

  const setHiddenFields = useCallback((feuilleId: string, fieldKeys: string[]) => {
    setState((prev) => {
      const next: SaisieTousVisibilityState = {
        ...prev,
        hiddenFields: { ...prev.hiddenFields, [feuilleId]: fieldKeys },
      };
      saveTableSettings(FEUILLE_ID, { [SETTING_KEY]: next }).catch(() => {});
      return next;
    });
  }, []);

  const isFeuilleVisible = useCallback(
    (feuilleId: string) => !state.hiddenFeuilles.includes(feuilleId),
    [state.hiddenFeuilles],
  );

  const isFieldVisible = useCallback(
    (feuilleId: string, fieldKey: string) => {
      const hidden = state.hiddenFields[feuilleId];
      return !hidden || !hidden.includes(fieldKey);
    },
    [state.hiddenFields],
  );

  const value = useMemo<ContextValue>(
    () => ({
      hiddenFeuilles: state.hiddenFeuilles,
      hiddenFields: state.hiddenFields,
      isFeuilleVisible,
      isFieldVisible,
      setHiddenFeuilles,
      setHiddenFields,
    }),
    [state, isFeuilleVisible, isFieldVisible, setHiddenFeuilles, setHiddenFields],
  );

  return (
    <SaisieTousVisibilityContext.Provider value={value}>
      {children}
    </SaisieTousVisibilityContext.Provider>
  );
}

export function useSaisieTousVisibility(): ContextValue {
  const ctx = useContext(SaisieTousVisibilityContext);
  if (!ctx) {
    return {
      hiddenFeuilles: [],
      hiddenFields: {},
      isFeuilleVisible: () => true,
      isFieldVisible: () => true,
      setHiddenFeuilles: () => {},
      setHiddenFields: () => {},
    };
  }
  return ctx;
}
