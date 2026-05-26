/**
 * API client pour les parametres de configuration des tableaux (ordre des colonnes)
 * et pour les renommages globaux (feuilles, categories, champs).
 */
import { getAuthHeaders } from './authStorage';

const API_BASE = (import.meta.env.VITE_API_URL as string) || 'http://127.0.0.1:8000';

export interface RenommageConfig {
  feuilleNames: Record<string, string>;
  categoryNames: Record<string, Record<string, string>>;
  fieldNames: Record<string, Record<string, string>>;
}

export async function fetchRenommage(): Promise<RenommageConfig> {
  const res = await fetch(`${API_BASE}/api/renommage/`, { headers: getAuthHeaders() });
  if (!res.ok) throw new Error(`API error: ${res.status}`);
  return (await res.json()) as RenommageConfig;
}

export async function saveRenommage(config: RenommageConfig): Promise<void> {
  const res = await fetch(`${API_BASE}/api/renommage/save/`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', ...getAuthHeaders() },
    body: JSON.stringify(config),
  });
  if (!res.ok) throw new Error(`API error: ${res.status}`);
}

export async function fetchTableSettings(feuilleId: string): Promise<Record<string, unknown>> {
  const res = await fetch(
    `${API_BASE}/api/table-settings/?feuille_id=${encodeURIComponent(feuilleId)}`,
    { headers: getAuthHeaders() }
  );
  if (!res.ok) throw new Error(`API error: ${res.status}`);
  return (await res.json()) as Record<string, unknown>;
}

export async function saveTableSettings(
  feuilleId: string,
  settings: Record<string, unknown>
): Promise<void> {
  const res = await fetch(`${API_BASE}/api/table-settings/save/`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', ...getAuthHeaders() },
    body: JSON.stringify({ feuille_id: feuilleId, settings }),
  });
  if (!res.ok) throw new Error(`API error: ${res.status}`);
}
