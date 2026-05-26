import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  COMPRESSEUR_K244_CATEGORIES as categories,
  COMPRESSEUR_K244_HOURS,
  type CompresseurK244HourKey,
  type HourRow,
} from '../../data/compresseurK244';
import { useCompresseurK244Labels } from '../../context/CompresseurK244LabelsContext';
import { useCompresseurK244Bounds } from '../../context/CompresseurK244BoundsContext';
import { useTableView } from '../../context/TableViewContext';
import { useRenommage } from '../../context/RenommageContext';
import ChartCompresseurK244, {
  type WeekCompresseurK244Data,
  type MonthCompresseurK244Data,
} from '../Charts/ChartCompresseurK244';
import { type DurationFilter } from '../Charts/ChartAnalysesLaboratoire';
import { fetchCompresseurK244ByDateRange } from '../../api/compresseurK244';
import { cacheKey, getCached, setCached } from '../../utils/fetchCache';

const FEUILLE_ID = 'compresseur-k244';

const allValueKeys: string[] = categories.flatMap((c) => c.subRows.filter(Boolean).map((s) => `${c.category}_${s}`));

function getValueKey(category: string, subRow: string): string {
  return `${category}_${subRow}`;
}

export interface TableCompresseurK244V2Props {
  data: HourRow[];
  onDataChange: (data: HourRow[]) => void;
  selectedDate: string;
  onDateChange: (date: string) => void;
  loading?: boolean;
  onValidate?: () => void;
  saving?: boolean;
  showValidateButton?: boolean;
  lastSavedData?: HourRow[] | null;
  sectionTitle?: string;
}

type ViewMode = 'matrice' | 'tendance';

const ICON_GRID = (
  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2} className="shrink-0" aria-hidden>
    <path strokeLinecap="round" strokeLinejoin="round" d="M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z" />
  </svg>
);
const ICON_CHART = (
  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2} className="shrink-0" aria-hidden>
    <path strokeLinecap="round" strokeLinejoin="round" d="M3 3v18h18M7 14l4-4 4 4 5-6" />
  </svg>
);
const ICON_PLUS = (
  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2.5} className="shrink-0" aria-hidden>
    <path strokeLinecap="round" d="M12 5v14M5 12h14" />
  </svg>
);
const ICON_CALENDAR = (
  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2} className="shrink-0" aria-hidden>
    <path strokeLinecap="round" strokeLinejoin="round" d="M8 7V3m8 4V3M3 11h18M5 5h14a2 2 0 012 2v12a2 2 0 01-2 2H5a2 2 0 01-2-2V7a2 2 0 012-2z" />
  </svg>
);
const CHEVRON_DOWN = (
  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" className="shrink-0" aria-hidden>
    <path fillRule="evenodd" clipRule="evenodd" d="M5.29 8.29a1 1 0 011.42 0L12 13.58l5.29-5.3a1 1 0 011.42 1.42l-6 6a1 1 0 01-1.42 0l-6-6a1 1 0 010-1.42z" fill="currentColor" />
  </svg>
);
const CHECK = (
  <svg className="h-4 w-4 shrink-0 text-primary" fill="currentColor" viewBox="0 0 20 20" aria-hidden>
    <path fillRule="evenodd" d="M16.7 5.3a1 1 0 010 1.4l-8 8a1 1 0 01-1.4 0l-4-4a1 1 0 011.4-1.4L8 12.6l7.3-7.3a1 1 0 011.4 0z" clipRule="evenodd" />
  </svg>
);

function formatDisplay(val: string): string {
  if (val === '' || val == null) return '';
  const n = parseFloat(String(val).replace(',', '.'));
  return Number.isNaN(n) ? val : String(n);
}

function updateCell(data: HourRow[], hour: string, valueKey: string, value: string): HourRow[] {
  return data.map((row) => {
    if (row.hour !== hour) return row;
    return { ...row, values: { ...row.values, [valueKey]: value } };
  });
}

function localDateStr(d: Date): string {
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
}

function isoWeekFromDate(ymd: string): string {
  const [y, m, d] = ymd.split('-').map(Number);
  const date = new Date(Date.UTC(y, (m ?? 1) - 1, d ?? 1));
  const dayNum = date.getUTCDay() || 7;
  date.setUTCDate(date.getUTCDate() + 4 - dayNum);
  const yearStart = new Date(Date.UTC(date.getUTCFullYear(), 0, 1));
  const weekNum = Math.ceil((((date.getTime() - yearStart.getTime()) / 86400000) + 1) / 7);
  return `${date.getUTCFullYear()}-W${String(weekNum).padStart(2, '0')}`;
}

function monthFromDate(ymd: string): string {
  return ymd.slice(0, 7);
}

function isoWeekBounds(weekStr: string): { start: Date; end: Date } | null {
  const match = weekStr.match(/^(\d{4})-W(\d{2})$/);
  if (!match) return null;
  const year = parseInt(match[1], 10);
  const weekNum = parseInt(match[2], 10);
  const jan4 = new Date(year, 0, 4);
  const dayOfWeek = jan4.getDay();
  const daysToMonday = dayOfWeek === 0 ? 6 : dayOfWeek - 1;
  const monday1 = new Date(jan4.getFullYear(), jan4.getMonth(), jan4.getDate() - daysToMonday);
  const mondayN = new Date(monday1.getFullYear(), monday1.getMonth(), monday1.getDate() + (weekNum - 1) * 7);
  const sundayN = new Date(mondayN.getFullYear(), mondayN.getMonth(), mondayN.getDate() + 6);
  return { start: mondayN, end: sundayN };
}

const TableCompresseurK244V2: React.FC<TableCompresseurK244V2Props> = ({
  data,
  onDataChange,
  selectedDate,
  onDateChange,
  loading = false,
  onValidate,
  saving = false,
  showValidateButton = false,
  lastSavedData = null,
  sectionTitle,
}) => {
  const { getHourLabel } = useCompresseurK244Labels();
  const { getCategoryLabel: _getCat, getFieldLabel } = useRenommage();
  const getCategoryLabel = useCallback((cat: string) => _getCat(FEUILLE_ID, cat), [_getCat]);
  const getMeasureLabel = useCallback((key: string, defaultLabel?: string) => getFieldLabel(FEUILLE_ID, key, defaultLabel ?? key), [getFieldLabel]);
  const { isOutOfBounds } = useCompresseurK244Bounds();
  const { canEdit } = useTableView();

  const [viewMode, setViewMode] = useState<ViewMode>('matrice');

  // Tendance state
  const [tendanceDuration, setTendanceDuration] = useState<DurationFilter>('day');
  const [tendanceIndicateur, setTendanceIndicateur] = useState<string>(allValueKeys[0] ?? '');
  const [weekData, setWeekData] = useState<WeekCompresseurK244Data | null>(null);
  const [monthData, setMonthData] = useState<MonthCompresseurK244Data | null>(null);
  const [loadingWeek, setLoadingWeek] = useState(false);
  const [loadingMonth, setLoadingMonth] = useState(false);

  const tendanceWeek = useMemo(() => isoWeekFromDate(selectedDate), [selectedDate]);
  const tendanceMonth = useMemo(() => monthFromDate(selectedDate), [selectedDate]);

  // Hors-spec count
  const horsSpecCount = useMemo(() => {
    let count = 0;
    COMPRESSEUR_K244_HOURS.forEach((hour) => {
      const row = data.find((r) => r.hour === hour);
      if (!row) return;
      categories.forEach((cat) => {
        cat.subRows.filter(Boolean).forEach((sub) => {
          const key = getValueKey(cat.category, sub);
          if (isOutOfBounds(key, row.values?.[key] ?? '')) count++;
        });
      });
    });
    return count;
  }, [data, isOutOfBounds]);

  // Fetch Semaine
  useEffect(() => {
    if (viewMode !== 'tendance' || tendanceDuration !== 'week') return;
    const key = cacheKey('compresseur-k244', 'week', tendanceWeek);
    const cached = getCached<WeekCompresseurK244Data>(key);
    if (cached !== null) { setWeekData(cached); return; }
    const bounds = isoWeekBounds(tendanceWeek);
    if (!bounds) return;
    const dates: string[] = [];
    for (let i = 0; i < 7; i++) {
      const d = new Date(bounds.start);
      d.setDate(bounds.start.getDate() + i);
      dates.push(localDateStr(d));
    }
    let cancelled = false;
    setLoadingWeek(true);
    fetchCompresseurK244ByDateRange(dates[0], dates[dates.length - 1])
      .then((response) => {
        const rowsByDate: Record<string, HourRow[]> = {};
        dates.forEach((d) => { rowsByDate[d] = response[d] ?? []; });
        const payload: WeekCompresseurK244Data = { dates, rowsByDate };
        setCached(key, payload);
        if (!cancelled) setWeekData(payload);
      })
      .catch(() => { if (!cancelled) setWeekData({ dates, rowsByDate: Object.fromEntries(dates.map((d) => [d, []])) }); })
      .finally(() => { if (!cancelled) setLoadingWeek(false); });
    return () => { cancelled = true; };
  }, [viewMode, tendanceDuration, tendanceWeek]);

  // Fetch Mois
  useEffect(() => {
    if (viewMode !== 'tendance' || tendanceDuration !== 'month') return;
    if (!/^\d{4}-\d{2}$/.test(tendanceMonth)) return;
    const key = cacheKey('compresseur-k244', 'month', tendanceMonth);
    const cached = getCached<MonthCompresseurK244Data>(key);
    if (cached !== null) { setMonthData(cached); return; }
    const [yearStr, monthStr] = tendanceMonth.split('-');
    const year = parseInt(yearStr, 10);
    const month = parseInt(monthStr, 10);
    if (!Number.isFinite(year) || !Number.isFinite(month)) return;
    const daysInMonth = new Date(year, month, 0).getDate();
    const dates: string[] = [];
    for (let day = 1; day <= daysInMonth; day++) {
      dates.push(localDateStr(new Date(year, month - 1, day)));
    }
    let cancelled = false;
    setLoadingMonth(true);
    fetchCompresseurK244ByDateRange(dates[0], dates[dates.length - 1])
      .then((response) => {
        const rowsByDate: Record<string, HourRow[]> = {};
        dates.forEach((d) => { rowsByDate[d] = response[d] ?? []; });
        const payload: MonthCompresseurK244Data = { dates, rowsByDate };
        setCached(key, payload);
        if (!cancelled) setMonthData(payload);
      })
      .catch(() => { if (!cancelled) setMonthData({ dates, rowsByDate: Object.fromEntries(dates.map((d) => [d, []])) }); })
      .finally(() => { if (!cancelled) setLoadingMonth(false); });
    return () => { cancelled = true; };
  }, [viewMode, tendanceDuration, tendanceMonth]);

  // tendanceHasData
  const tendanceHasData = useMemo(() => {
    const k = tendanceIndicateur;
    const rowsHaveValue = (rows: HourRow[]) =>
      rows.some((row) => (row.values?.[k] ?? '').toString().trim() !== '');
    if (tendanceDuration === 'day') return rowsHaveValue(data);
    if (tendanceDuration === 'week') return weekData ? Object.values(weekData.rowsByDate).some(rowsHaveValue) : false;
    if (tendanceDuration === 'month') return monthData ? Object.values(monthData.rowsByDate).some(rowsHaveValue) : false;
    return false;
  }, [tendanceDuration, tendanceIndicateur, data, weekData, monthData]);

  // Dropdowns
  const [openDropdown, setOpenDropdown] = useState<string | null>(null);
  const dropdownRef = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const onClick = (e: MouseEvent) => {
      if (!dropdownRef.current) return;
      if (!dropdownRef.current.contains(e.target as Node)) setOpenDropdown(null);
    };
    if (openDropdown) {
      document.addEventListener('mousedown', onClick);
      return () => document.removeEventListener('mousedown', onClick);
    }
  }, [openDropdown]);

  // Date picker
  const dateInputRef = useRef<HTMLInputElement>(null);
  const openDatePicker = () => {
    const input = dateInputRef.current;
    if (!input) return;
    input.focus();
    if (typeof (input as HTMLInputElement & { showPicker?: () => void }).showPicker === 'function') {
      (input as HTMLInputElement & { showPicker: () => void }).showPicker();
    }
  };

  // Edition
  const handleEdit = useCallback(
    (hour: string, valueKey: string, value: string) => {
      if (value !== '' && !/^-?\d*[.,]?\d*$/.test(value)) return;
      onDataChange(updateCell(data, hour, valueKey, value));
    },
    [data, onDataChange]
  );

  const switchToSaisie = () => setViewMode('matrice');

  // Helpers render
  const filterPillClass = (active: boolean) =>
    `inline-flex items-center gap-2 rounded-lg border px-3 py-1.5 text-xs font-medium transition ${
      active
        ? 'border-primary/40 bg-primary/10 text-primary dark:border-primary/60 dark:bg-primary/20 dark:text-white'
        : 'border-stroke bg-white text-bodydark2 hover:border-primary/40 hover:text-primary dark:border-strokedark dark:bg-boxdark dark:text-bodydark dark:hover:border-primary/60 dark:hover:text-white'
    }`;

  const dropdownPanelClass =
    'absolute left-0 top-full z-40 mt-2 min-w-[16rem] max-h-72 overflow-y-auto rounded-xl border border-stroke bg-white py-2 shadow-xl dark:border-strokedark dark:bg-boxdark';

  const dropdownItem = (label: string, selected: boolean, onClick: () => void) => (
    <button
      type="button"
      onClick={onClick}
      className={`flex w-full items-center gap-2 px-4 py-2 text-left text-sm transition ${
        selected ? 'bg-primary/10 font-medium text-primary dark:bg-primary/20 dark:text-white' : 'text-bodydark2 hover:bg-gray-2 dark:text-bodydark dark:hover:bg-meta-4/60'
      }`}
    >
      {selected && CHECK}
      <span className="truncate">{label}</span>
    </button>
  );

  // Header
  const header = (
    <div className="flex flex-wrap items-center justify-between gap-3">
      <div className="flex items-center gap-4">
        <h1 className="text-xl font-semibold text-black dark:text-white">
          {sectionTitle ?? 'Compresseur K 244'}
        </h1>
        <div className="relative">
          <input
            ref={dateInputRef}
            type="date"
            value={selectedDate}
            max={new Date().toISOString().slice(0, 10)}
            onChange={(e) => onDateChange(e.target.value)}
            className="absolute left-0 bottom-0 h-0 w-0 opacity-0 pointer-events-none"
            aria-hidden
          />
          <button
            type="button"
            onClick={openDatePicker}
            className="inline-flex items-center gap-2 rounded-lg border border-stroke bg-white px-3 py-1.5 text-sm font-medium text-black shadow-sm transition hover:border-primary/50 hover:text-primary dark:border-strokedark dark:bg-boxdark dark:text-white dark:hover:border-primary/60"
          >
            {ICON_CALENDAR}
            {new Date(selectedDate + 'T00:00:00').toLocaleDateString('fr-FR', { day: '2-digit', month: 'short', year: 'numeric' })}
          </button>
        </div>
        {horsSpecCount > 0 && (
          <span className="inline-flex items-center gap-1.5 rounded-full bg-red-100 px-2.5 py-1 text-xs font-medium text-red-700 dark:bg-red-500/15 dark:text-red-300">
            <span className="h-1.5 w-1.5 rounded-full bg-red-500" />
            {horsSpecCount} hors-spec
          </span>
        )}
      </div>

      <div className="flex items-center gap-2">
        <div className="inline-flex items-center rounded-lg border border-stroke bg-white p-0.5 shadow-sm dark:border-strokedark dark:bg-boxdark">
          <button
            type="button"
            onClick={() => setViewMode('matrice')}
            className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-sm font-medium transition ${
              viewMode === 'matrice' ? 'bg-primary text-white shadow-sm' : 'text-bodydark2 hover:text-primary dark:text-bodydark dark:hover:text-white'
            }`}
          >
            {ICON_GRID} Matrice
          </button>
          <button
            type="button"
            onClick={() => setViewMode('tendance')}
            className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-sm font-medium transition ${
              viewMode === 'tendance' ? 'bg-primary text-white shadow-sm' : 'text-bodydark2 hover:text-primary dark:text-bodydark dark:hover:text-white'
            }`}
          >
            {ICON_CHART} Tendance
          </button>
        </div>

        {canEdit && (
          <button
            type="button"
            onClick={switchToSaisie}
            className="inline-flex items-center gap-1.5 rounded-lg bg-primary px-3 py-1.5 text-sm font-medium text-white shadow-sm transition hover:bg-primary/90"
          >
            {ICON_PLUS} Saisir
          </button>
        )}

        {showValidateButton && (
          <button
            type="button"
            onClick={() => onValidate?.()}
            disabled={saving}
            className="inline-flex items-center gap-2 rounded-lg bg-emerald-600 px-3 py-1.5 text-sm font-medium text-white shadow-sm transition hover:bg-emerald-700 disabled:opacity-70"
          >
            {saving ? (
              <>
                <span className="h-3.5 w-3.5 animate-spin rounded-full border-2 border-white border-t-transparent" />
                Enregistrement…
              </>
            ) : (
              'Enregistrer'
            )}
          </button>
        )}
      </div>
    </div>
  );

  // Matrix view
  const [focusedCell, setFocusedCell] = useState<{ hour: string; valueKey: string } | null>(null);
  const matrixTableRef = useRef<HTMLTableElement>(null);

  const matrixRows = useMemo(() => {
    return categories.flatMap((cat) =>
      cat.subRows.filter(Boolean).map((sub, idxInCat, arr) => ({
        categoryKey: cat.category,
        subRow: sub,
        valueKey: getValueKey(cat.category, sub),
        isFirstInCategory: idxInCat === 0,
        categorySize: arr.length,
      }))
    );
  }, []);

  const getCellState = (hour: string, valueKey: string) => {
    const row = data.find((r) => r.hour === hour);
    const value = row?.values?.[valueKey] ?? '';
    const savedRow = lastSavedData?.find((r) => r.hour === hour);
    const savedValue = savedRow?.values?.[valueKey];
    const isModified = savedRow != null && savedValue !== undefined && savedValue !== value;
    const isHorsSpec = isOutOfBounds(valueKey, value);
    return { value, isHorsSpec, isModified };
  };

  const handleMatrixKeyDown = (e: React.KeyboardEvent<HTMLTableElement>) => {
    if (!canEdit) return;
    const target = e.target as HTMLElement;
    if (target.tagName !== 'INPUT') return;
    const r = parseInt(target.getAttribute('data-row') ?? '', 10);
    const c = parseInt(target.getAttribute('data-col') ?? '', 10);
    if (Number.isNaN(r) || Number.isNaN(c)) return;
    let nr = r;
    let nc = c;
    switch (e.key) {
      case 'Enter': if (showValidateButton) { e.preventDefault(); onValidate?.(); } return;
      case 'ArrowUp': nr = r - 1; break;
      case 'ArrowDown': nr = r + 1; break;
      case 'ArrowLeft': nc = c - 1; break;
      case 'ArrowRight':
      case 'Tab':
        if (!e.shiftKey) nc = c + 1; else nc = c - 1;
        break;
      default: return;
    }
    const next = matrixTableRef.current?.querySelector<HTMLInputElement>(
      `input[data-row="${nr}"][data-col="${nc}"]`
    );
    if (next) {
      e.preventDefault();
      next.focus();
      next.select?.();
    }
  };

  const matrixView = (
    <div className="flex min-h-0 flex-1 flex-col gap-3 overflow-hidden">
      <div className="flex flex-wrap items-center gap-3 rounded-xl border border-stroke bg-white px-3 py-2 shadow-sm dark:border-strokedark dark:bg-boxdark">
        <span className="text-xs font-semibold uppercase tracking-wide text-bodydark2 dark:text-bodydark">
          Vue matrice
        </span>
        <span className="text-[11px] text-bodydark2/80">
          {COMPRESSEUR_K244_HOURS.length} créneaux × {matrixRows.length} tags groupés par catégorie
        </span>
      </div>

      <div className="min-h-0 flex-1 overflow-auto rounded-xl border border-stroke bg-white shadow-sm dark:border-strokedark dark:bg-boxdark">
        <table
          ref={matrixTableRef}
          onKeyDown={handleMatrixKeyDown}
          className="w-full border-collapse"
        >
          <thead className="sticky top-0 z-20">
            <tr>
              <th className="sticky left-0 z-10 w-[9rem] min-w-[9rem] max-w-[9rem] border-b border-r border-stroke bg-gray-50 px-3 py-2 text-left text-xs font-semibold uppercase tracking-wide text-bodydark2 dark:border-strokedark dark:bg-meta-4/40 dark:text-bodydark">
                Catégorie
              </th>
              <th className="sticky left-[9rem] z-10 w-[15rem] min-w-[15rem] max-w-[15rem] border-b border-r border-stroke bg-gray-50 px-3 py-2 text-left text-xs font-semibold uppercase tracking-wide text-bodydark2 dark:border-strokedark dark:bg-meta-4/40 dark:text-bodydark">
                Tag
              </th>
              {COMPRESSEUR_K244_HOURS.map((h) => (
                <th key={h} className="border-b border-stroke bg-gray-50 px-2 py-2 text-center text-xs font-semibold uppercase tracking-wide text-bodydark2 dark:border-strokedark dark:bg-meta-4/40 dark:text-bodydark">
                  {getHourLabel(h as CompresseurK244HourKey)}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {matrixRows.map((row, r) => {
              const isAltCategoryBlock = categories
                .findIndex((c) => c.category === row.categoryKey) % 2 === 1;
              return (
                <tr key={row.valueKey} className={`border-t border-stroke/60 dark:border-strokedark/70 ${isAltCategoryBlock ? 'bg-gray-50/40 dark:bg-meta-4/20' : ''}`}>
                  {row.isFirstInCategory && (
                    <td
                      rowSpan={row.categorySize}
                      className={`sticky left-0 z-[5] w-[9rem] min-w-[9rem] max-w-[9rem] border-r border-stroke px-3 py-2 align-middle text-xs text-bodydark2 dark:border-strokedark dark:text-bodydark ${
                        isAltCategoryBlock ? 'bg-gray-50 dark:bg-meta-4/30' : 'bg-white dark:bg-boxdark'
                      }`}
                    >
                      <span className="block truncate capitalize" title={getCategoryLabel(row.categoryKey) || '—'}>
                        {getCategoryLabel(row.categoryKey) || '—'}
                      </span>
                    </td>
                  )}
                  <td
                    className={`sticky left-[9rem] z-[5] w-[15rem] min-w-[15rem] max-w-[15rem] border-r border-stroke px-3 py-2 text-xs text-bodydark2 dark:border-strokedark dark:text-bodydark ${
                      isAltCategoryBlock ? 'bg-gray-50 dark:bg-meta-4/30' : 'bg-white dark:bg-boxdark'
                    }`}
                  >
                    <span className="block truncate" title={getMeasureLabel(row.valueKey, row.subRow)}>
                      {getMeasureLabel(row.valueKey, row.subRow)}
                    </span>
                  </td>
                  {COMPRESSEUR_K244_HOURS.map((hour, c) => {
                    const { value, isHorsSpec, isModified } = getCellState(hour, row.valueKey);
                    const isFocused = focusedCell?.hour === hour && focusedCell?.valueKey === row.valueKey;
                    return (
                      <td
                        key={hour}
                        className={`border border-stroke/60 px-0 py-0 align-middle dark:border-strokedark/70 ${
                          isHorsSpec
                            ? 'bg-red-50 dark:bg-red-500/10'
                            : isModified
                              ? 'bg-amber-50 dark:bg-amber-500/10'
                              : ''
                        }`}
                      >
                        <input
                          type="text"
                          inputMode="decimal"
                          readOnly={!canEdit}
                          value={isFocused ? value : formatDisplay(value)}
                          onFocus={() => setFocusedCell({ hour, valueKey: row.valueKey })}
                          onBlur={() => setFocusedCell(null)}
                          onChange={(e) => handleEdit(hour, row.valueKey, e.target.value)}
                          data-row={r}
                          data-col={c}
                          className={`h-10 w-full bg-transparent px-2 text-right text-sm font-medium tabular-nums outline-none ${
                            isHorsSpec ? 'text-red-700 dark:text-red-200' : 'text-black dark:text-white'
                          } focus:ring-2 focus:ring-primary/30`}
                          placeholder="—"
                        />
                      </td>
                    );
                  })}
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      <div className="flex items-center justify-between rounded-xl border border-stroke bg-white px-3 py-2 text-xs text-bodydark2 shadow-sm dark:border-strokedark dark:bg-boxdark dark:text-bodydark">
        <span>
          <kbd className="rounded border border-stroke px-1 dark:border-strokedark">Tab</kbd> suivant
          {' · '}
          <kbd className="rounded border border-stroke px-1 dark:border-strokedark">↑↓←→</kbd> naviguer
          {' · '}
          <kbd className="rounded border border-stroke px-1 dark:border-strokedark">Entrée</kbd> enregistrer
        </span>
        <span className="inline-flex items-center gap-3">
          <span className="inline-flex items-center gap-1.5">
            <span className="inline-block h-2 w-2 rounded-sm bg-amber-400" />
            Modifié
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="inline-block h-2 w-2 rounded-sm bg-red-400" />
            Hors-spec
          </span>
        </span>
      </div>
    </div>
  );

  // Tendance view
  const tendanceView = (
    <div className="flex min-h-0 flex-1 flex-col gap-3 overflow-hidden">
      <div className="flex flex-wrap items-center gap-3 rounded-xl border border-stroke bg-white px-3 py-2 shadow-sm dark:border-strokedark dark:bg-boxdark" ref={dropdownRef}>
        <span className="text-xs font-semibold uppercase tracking-wide text-bodydark2 dark:text-bodydark">Période</span>
        <div className="inline-flex items-center rounded-lg border border-stroke bg-gray-50 p-0.5 dark:border-strokedark dark:bg-meta-4/40">
          {(
            [
              ['day', 'Jour'],
              ['week', 'Semaine'],
              ['month', 'Mois'],
            ] as Array<[DurationFilter, string]>
          ).map(([key, label]) => (
            <button
              key={key}
              type="button"
              onClick={() => setTendanceDuration(key)}
              className={`rounded-md px-3 py-1 text-xs font-medium transition ${
                tendanceDuration === key
                  ? 'bg-primary text-white shadow-sm'
                  : 'text-bodydark2 hover:text-primary dark:text-bodydark dark:hover:text-white'
              }`}
            >
              {label}
            </button>
          ))}
        </div>

        <div className="relative">
          <button
            type="button"
            onClick={() => setOpenDropdown(openDropdown === 'tendance-indicateur' ? null : 'tendance-indicateur')}
            className={filterPillClass(true)}
          >
            Indicateur · {(() => {
              const sub = tendanceIndicateur.replace(/^[^_]*_/, '');
              return getMeasureLabel(tendanceIndicateur, sub) || '—';
            })()}
            {CHEVRON_DOWN}
          </button>
          {openDropdown === 'tendance-indicateur' && (
            <div className={dropdownPanelClass + ' min-w-[26rem]'}>
              {allValueKeys.map((k) => {
                const cat = categories.find((c) => c.subRows.some((s) => getValueKey(c.category, s) === k));
                const sub = k.replace(/^[^_]*_/, '');
                return dropdownItem(
                  getMeasureLabel(k, sub) + (cat?.category ? ` · ${getCategoryLabel(cat.category)}` : ''),
                  tendanceIndicateur === k,
                  () => {
                    setTendanceIndicateur(k);
                    setOpenDropdown(null);
                  }
                );
              })}
            </div>
          )}
        </div>

        <span className="ml-auto text-[11px] text-bodydark2/70">
          {tendanceDuration === 'day' && new Date(selectedDate + 'T00:00:00').toLocaleDateString('fr-FR', { day: '2-digit', month: 'long', year: 'numeric' })}
          {tendanceDuration === 'week' && `Semaine ${tendanceWeek}`}
          {tendanceDuration === 'month' && new Date(selectedDate + 'T00:00:00').toLocaleDateString('fr-FR', { month: 'long', year: 'numeric' })}
        </span>
      </div>

      <div className="flex min-h-[24rem] flex-1 flex-col overflow-auto rounded-xl border border-stroke bg-white p-4 shadow-sm dark:border-strokedark dark:bg-boxdark">
        {(() => {
          const isCurrentlyLoading =
            (tendanceDuration === 'week' && loadingWeek) ||
            (tendanceDuration === 'month' && loadingMonth);
          if (isCurrentlyLoading) {
            return (
              <div className="flex flex-1 items-center justify-center text-sm text-bodydark2">
                <span className="inline-flex items-center gap-2">
                  <span className="h-3.5 w-3.5 animate-spin rounded-full border-2 border-primary border-t-transparent" />
                  Chargement…
                </span>
              </div>
            );
          }
          if (!tendanceHasData) {
            const periodLabel =
              tendanceDuration === 'day'
                ? new Date(selectedDate + 'T00:00:00').toLocaleDateString('fr-FR', { day: '2-digit', month: 'long', year: 'numeric' })
                : tendanceDuration === 'week'
                  ? `la semaine ${tendanceWeek}`
                  : new Date(selectedDate + 'T00:00:00').toLocaleDateString('fr-FR', { month: 'long', year: 'numeric' });
            return (
              <div className="flex flex-1 flex-col items-center justify-center gap-3 px-4 text-center">
                <div className="flex h-12 w-12 items-center justify-center rounded-full bg-primary/10 text-primary">
                  {ICON_CHART}
                </div>
                <p className="text-sm font-medium text-black dark:text-white">Aucune donnée à afficher</p>
                <p className="max-w-md text-xs text-bodydark2">
                  Aucune valeur saisie pour <span className="font-medium">{getMeasureLabel(tendanceIndicateur, tendanceIndicateur.replace(/^[^_]*_/, ''))}</span> sur {periodLabel}.
                  Change de période ou d'indicateur.
                </p>
              </div>
            );
          }
          return (
            <ChartCompresseurK244
              data={data}
              embedded={false}
              duration={tendanceDuration}
              selectedDate={tendanceDuration === 'day' ? selectedDate : undefined}
              selectedWeek={tendanceDuration === 'week' ? tendanceWeek : undefined}
              selectedMonth={tendanceDuration === 'month' ? tendanceMonth : undefined}
              selectedIndicateur={tendanceIndicateur}
              onIndicateurChange={setTendanceIndicateur}
              weekCompresseurK244Data={tendanceDuration === 'week' ? weekData ?? undefined : undefined}
              monthCompresseurK244Data={tendanceDuration === 'month' ? monthData ?? undefined : undefined}
              chartHeight={520}
            />
          );
        })()}
      </div>
    </div>
  );

  return (
    <div className="relative flex min-h-0 flex-1 flex-col gap-4 overflow-hidden">
      {loading && (
        <div className="absolute inset-0 z-30 flex items-center justify-center bg-white/70 backdrop-blur-sm dark:bg-boxdark/70">
          <div className="inline-flex items-center gap-2 rounded-lg border border-stroke bg-white px-3 py-1.5 text-sm font-medium text-primary shadow dark:border-strokedark dark:bg-boxdark">
            <span className="h-3.5 w-3.5 animate-spin rounded-full border-2 border-primary border-t-transparent" />
            Chargement…
          </div>
        </div>
      )}

      {header}

      {viewMode === 'matrice' ? matrixView : tendanceView}
    </div>
  );
};

export default TableCompresseurK244V2;
