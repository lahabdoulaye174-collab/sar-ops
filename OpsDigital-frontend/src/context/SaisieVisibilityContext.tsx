import React, { createContext, useContext, useState, useEffect } from 'react';
import { FEUILLES_CONFIG } from '../types/feuilles';
import { fetchTableSettings, saveTableSettings } from '../api/tableSettings';

type FeuilleVisibility = {
  visible: boolean;
  hiddenFields: string[];
};

type VisibilityConfig = Record<string, FeuilleVisibility>;

const FEUILLE_ID = 'saisie-visibility';
const SETTING_KEY = 'config';

const buildDefault = (): VisibilityConfig => {
  const config: VisibilityConfig = {};
  for (const feuille of FEUILLES_CONFIG) {
    config[feuille.id] = { visible: true, hiddenFields: [] };
  }
  return config;
};

interface SaisieVisibilityContextType {
  config: VisibilityConfig;
  isFeuilleVisible: (id: string) => boolean;
  toggleFeuille: (id: string) => void;
  isFieldVisible: (feuilleId: string, fieldKey: string) => boolean;
  toggleField: (feuilleId: string, fieldKey: string) => void;
  setBulkFieldsVisibility: (feuilleId: string, fieldKeys: string[], visible: boolean) => void;
}

const SaisieVisibilityContext = createContext<SaisieVisibilityContextType | null>(null);

export const SaisieVisibilityProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [config, setConfig] = useState<VisibilityConfig>(buildDefault);

  useEffect(() => {
    fetchTableSettings(FEUILLE_ID)
      .then((s) => {
        const remote = s[SETTING_KEY];
        if (remote && typeof remote === 'object') {
          setConfig({ ...buildDefault(), ...(remote as VisibilityConfig) });
        }
      })
      .catch(() => {});
  }, []);

  const save = (next: VisibilityConfig) => {
    setConfig(next);
    saveTableSettings(FEUILLE_ID, { [SETTING_KEY]: next }).catch(() => {});
  };

  const isFeuilleVisible = (id: string) => config[id]?.visible ?? true;

  const toggleFeuille = (id: string) => {
    save({ ...config, [id]: { ...config[id], visible: !isFeuilleVisible(id) } });
  };

  const isFieldVisible = (feuilleId: string, fieldKey: string) =>
    !(config[feuilleId]?.hiddenFields ?? []).includes(fieldKey);

  const toggleField = (feuilleId: string, fieldKey: string) => {
    const hidden = config[feuilleId]?.hiddenFields ?? [];
    save({
      ...config,
      [feuilleId]: {
        ...config[feuilleId],
        hiddenFields: hidden.includes(fieldKey)
          ? hidden.filter((k) => k !== fieldKey)
          : [...hidden, fieldKey],
      },
    });
  };

  const setBulkFieldsVisibility = (feuilleId: string, fieldKeys: string[], visible: boolean) => {
    const currentHidden = config[feuilleId]?.hiddenFields ?? [];
    const newHidden = visible
      ? currentHidden.filter((k) => !fieldKeys.includes(k))
      : [...new Set([...currentHidden, ...fieldKeys])];
    save({ ...config, [feuilleId]: { ...config[feuilleId], hiddenFields: newHidden } });
  };

  return (
    <SaisieVisibilityContext.Provider
      value={{ config, isFeuilleVisible, toggleFeuille, isFieldVisible, toggleField, setBulkFieldsVisibility }}
    >
      {children}
    </SaisieVisibilityContext.Provider>
  );
};

export const useSaisieVisibility = () => {
  const ctx = useContext(SaisieVisibilityContext);
  if (!ctx) throw new Error('useSaisieVisibility must be used within SaisieVisibilityProvider');
  return ctx;
};
