import { getAuthHeaders } from './authStorage';

const API_BASE = (import.meta.env.VITE_API_URL as string) || 'http://127.0.0.1:8000';

export interface BacTagConfigItem {
  id?: number;
  product_slug: string;
  bac_name: string;
  ip21_tag: string;
  order: number;
}

export async function fetchBacTagConfigs(): Promise<BacTagConfigItem[]> {
  const res = await fetch(`${API_BASE}/api/bac-tag-configs/`, {
    headers: getAuthHeaders(),
  });
  if (!res.ok) throw new Error(`API error: ${res.status}`);
  return (await res.json()) as BacTagConfigItem[];
}

export async function createBacTagConfig(item: Omit<BacTagConfigItem, 'id'>): Promise<BacTagConfigItem> {
  const res = await fetch(`${API_BASE}/api/bac-tag-configs/`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', ...getAuthHeaders() },
    body: JSON.stringify(item),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({})) as Record<string, unknown>;
    throw new Error(JSON.stringify(err));
  }
  return (await res.json()) as BacTagConfigItem;
}

export async function updateBacTagConfig(id: number, item: Partial<BacTagConfigItem>): Promise<BacTagConfigItem> {
  const res = await fetch(`${API_BASE}/api/bac-tag-configs/${id}/`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json', ...getAuthHeaders() },
    body: JSON.stringify(item),
  });
  if (!res.ok) throw new Error(`API error: ${res.status}`);
  return (await res.json()) as BacTagConfigItem;
}

export async function deleteBacTagConfig(id: number): Promise<void> {
  const res = await fetch(`${API_BASE}/api/bac-tag-configs/${id}/`, {
    method: 'DELETE',
    headers: getAuthHeaders(),
  });
  if (!res.ok) throw new Error(`API error: ${res.status}`);
}
