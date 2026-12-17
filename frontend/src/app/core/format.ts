/** Formatage des nombres en français, avec un nombre de chiffres significatifs adapté. */
export function fmt(v: unknown, digits = 3): string {
  if (v === null || v === undefined || v === '') return '—';
  if (typeof v !== 'number') return String(v);
  if (!isFinite(v)) return '—';
  const a = Math.abs(v);
  let maxFrac: number;
  if (a === 0 || Number.isInteger(v)) maxFrac = 0;
  else if (a >= 1000) maxFrac = 0;
  else if (a >= 100) maxFrac = 1;
  else if (a >= 10) maxFrac = 1;
  else if (a >= 1) maxFrac = 2;
  else maxFrac = Math.min(4, Math.max(digits, -Math.floor(Math.log10(a)) + 1));
  return v.toLocaleString('fr-FR', { maximumFractionDigits: maxFrac });
}

export function pct(v: number): string {
  const s = (v * 100).toLocaleString('fr-FR', { maximumFractionDigits: 1 });
  return (v > 0 ? '+' : '') + s + ' %';
}

export const SCENARIO_COLORS: Record<string, string> = {
  A: 'var(--sc-a)',
  B: 'var(--sc-b)',
  C: 'var(--sc-c)',
};

export const SCENARIO_NAMES: Record<string, string> = {
  A: 'A · classique',
  B: 'B · PQ sans edge',
  C: 'C · PQ avec edge',
};

/** Extrait l'unité éventuelle à la fin d'un nom de colonne : "Latence … (ms)" → "ms". */
export function unitOf(col: string): string {
  const m = col.match(/\(([^()]*)\)\s*$/);
  return m ? m[1] : '';
}

export function niceTicks(min: number, max: number, count = 5): number[] {
  if (max === min) max = min + 1;
  const span = max - min;
  const step0 = Math.pow(10, Math.floor(Math.log10(span / count)));
  const err = (count * step0) / span;
  const step = step0 * (err <= 0.15 ? 10 : err <= 0.35 ? 5 : err <= 0.75 ? 2 : 1);
  const start = Math.floor(min / step) * step;
  const ticks: number[] = [];
  for (let v = start; v <= max + step * 0.5; v += step) ticks.push(+v.toPrecision(12));
  return ticks;
}
