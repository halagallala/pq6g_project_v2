import { ChangeDetectionStrategy, Component, computed, effect, inject, input, signal } from '@angular/core';
import { DatePipe } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { ApiService, Experiment, Table } from '../core/api.service';
import { SCENARIO_COLORS, SCENARIO_NAMES, fmt, unitOf } from '../core/format';
import { BarChart, BarSeries } from '../shared/bar-chart';
import { DataTable } from '../shared/data-table';
import { HBarChart, HBarRow } from '../shared/hbar-chart';
import { LineChart, LineSeries } from '../shared/line-chart';

type Kind = 'bar' | 'line' | 'hbar' | 'main';

/** Une mesure clé affichée en graphique : colonne du tableau, pourquoi elle compte, échelle log par défaut. */
interface Key { m: string; why: string; log?: boolean }

const LAT = "Latence jusqu'à l'acceptation par le registre p50 (ms)";
const LAT95 = "Latence jusqu'à l'acceptation p95 (ms)";
const OCT = 'Octets radio totaux par transaction (octets)';

const CFG: Record<string, { kind: Kind; logX?: boolean; xLabel?: string; note: string; noQuestion?: boolean; keys: Key[] }> = {
  main: { kind: 'main', note: 'Bilan de référence : médiane des répétitions pour A, B et C.', keys: [
    { m: 'ALERTE : délai dépassement → acceptation par le registre (1re alerte), médiane', why: 'Le délai qui compte pour la sécurité incendie.' },
    { m: 'ALERTE : délai dépassement → registre (1re alerte), 95e percentile', why: 'Le même délai dans les mauvais cas.' },
    { m: 'Octets radio totaux par transaction', why: 'Coût radio du post-quantique.' },
    { m: 'Nombre de sessions ouvertes', why: 'B ouvre une session (handshake ML-KEM) à chaque transaction.' },
    { m: "Latence jusqu'à l'acceptation par le registre, médiane", why: 'Latence de toutes les transactions, pas seulement des alertes.' },
    { m: "Part des transactions invalides rejetées dès l'edge", why: "Attaques arrêtées avant d'atteindre le registre." },
  ] },
  alert: { kind: 'bar', note: "Délai entre le dépassement de température et l'acceptation de l'alerte par le registre, par réseau.", keys: [
    { m: 'Alerte→registre p50', why: 'Délai typique de l\'alerte.', log: true },
    { m: 'Alerte→registre p95', why: 'Délai dans les mauvais cas (5 % les plus lents).', log: true },
  ] },
  attack: { kind: 'line', xLabel: "proba. d'attaque", note: '', noQuestion: true, keys: [
    { m: 'Invalides acceptées (doit être 0)', why: 'Critère de sécurité : doit rester à 0 pour A, B et C.' },
    { m: 'Rejet précoce (part)', why: "Part des attaques arrêtées dès l'edge (C) au lieu du registre." },
  ] },
  load: { kind: 'line', logX: true, xLabel: 'charge ×', note: "Fréquence d'envoi multipliée : le débit validé suit-il la charge offerte ?", keys: [
    { m: 'Débit de transactions validées (tx/s)', why: 'Combien de transactions le système valide par seconde.' },
    { m: LAT95, why: 'Ralentissement quand la charge augmente (saturation).', log: true },
  ] },
  network: { kind: 'bar', note: 'Profils réseau simulés : latence, débit, perte, MTU.', keys: [
    { m: LAT, why: 'Latence de bout en bout selon la radio.', log: true },
    { m: 'Ouverture de session (bout en bout) p50 (ms)', why: 'Coût du handshake ML-KEM sur une radio lente.', log: true },
  ] },
  loss: { kind: 'line', xLabel: 'taux de perte', note: 'Pertes de paquets radio (retransmissions).', keys: [
    { m: LAT95, why: 'Effet des pertes sur les cas lents.' },
    { m: 'Retransmissions par transaction (paquets)', why: 'Les grosses trames PQ sont fragmentées : plus de paquets à renvoyer.' },
  ] },
  devices: { kind: 'line', xLabel: 'capteurs', note: 'Nombre de capteurs simulés en parallèle.', keys: [
    { m: LAT, why: 'La latence tient-elle quand le nombre de capteurs augmente ?' },
    { m: 'Utilisation CPU du registre', why: 'Charge du registre (re-vérification des signatures).' },
  ] },
  devprof: { kind: 'bar', noQuestion: true, note: "Facteur d'hypothèse appliqué au temps CPU du capteur (pc, Raspberry-like, microcontrôleur). Énergie = modèle.", keys: [
    { m: LAT, why: 'Latence sur un capteur lent.', log: true },
    { m: 'Énergie appareil par transaction (MODÈLE) (mJ)', why: 'Coût batterie estimé (modèle, pas une mesure).', log: true },
  ] },
  ablation: { kind: 'hbar', note: "Une aide de l'edge ajoutée à B (B+…) ou retirée de C (C-…) à la fois.", keys: [
    { m: "Latence jusqu'à l'acceptation par le registre p50 (ms)", why: 'Quel mécanisme réduit le délai ?' },
    { m: OCT, why: 'Quel mécanisme réduit le trafic radio ?' },
  ] },
  kem_sig: { kind: 'hbar', note: 'Niveaux de sécurité ML-KEM-512/768/1024 × ML-DSA-44/65/87, scénario C.', keys: [
    { m: OCT, why: 'Taille sur la radio selon le niveau de sécurité.' },
    { m: LAT, why: 'Latence selon le niveau de sécurité.' },
  ] },
};

@Component({
  selector: 'app-experiments',
  imports: [DatePipe, FormsModule, RouterLink, BarChart, LineChart, HBarChart, DataTable],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './experiments.html',
  styleUrl: './experiments.scss',
})
export class Experiments {
  private api = inject(ApiService);
  readonly name = input<string>('alert');

  protected readonly order = ['main', 'alert', 'attack', 'load', 'network', 'loss', 'devices', 'devprof', 'ablation', 'kem_sig'];
  protected readonly titles: Record<string, string> = {
    main: 'Référence', alert: 'Alerte', attack: 'Attaques', load: 'Charge', network: 'Réseau', loss: 'Pertes',
    devices: 'Capteurs', devprof: 'Profil appareil', ablation: 'Ablation', kem_sig: 'ML-KEM × ML-DSA',
  };

  protected readonly exp = signal<Experiment | null>(null);
  protected readonly raw = signal<Table | null>(null);
  protected readonly error = signal<string | null>(null);
  protected readonly view = signal<'table' | 'raw' | 'fig'>('table');
  protected readonly fmt = fmt;
  protected readonly logs = signal<Record<string, boolean>>({});

  protected readonly cfg = computed(() => CFG[this.name()] ?? CFG['alert']);

  /** Texte sous le titre : question de l'expérience (sauf si masquée) et note. */
  protected readonly intro = computed(() =>
    [this.cfg().noQuestion ? '' : this.exp()?.question ?? '', this.cfg().note].filter((t) => t).join(' — '));

  /** Les mesures clés présentes dans le tableau (les autres restent visibles dans le tableau). */
  protected readonly panels = computed(() => {
    const e = this.exp();
    if (!e) return [];
    const has = (m: string) => this.cfg().kind === 'main'
      ? e.table.rows.some((r) => r['metrique'] === m)
      : e.table.columns.includes(m);
    const kind = this.cfg().kind;
    return this.cfg().keys.filter((k) => has(k.m)).map((k) => ({
      ...k,
      unit: this.unitFor(k.m),
      bar: kind === 'bar' ? this.bar(k.m) : null,
      main: kind === 'main' ? this.mainBars(k.m) : [],
      lines: kind === 'line' ? this.lines(k.m) : [],
      hbars: kind === 'hbar' ? this.hbars(k.m) : [],
    }));
  });

  protected readonly scenarioLegend = computed(() =>
    (this.cfg().kind === 'main' ? ['A', 'B', 'C'] : this.labels()).filter((l) => SCENARIO_NAMES[l]).map((l) => ({ name: SCENARIO_NAMES[l], color: SCENARIO_COLORS[l] })));

  private unitFor(m: string): string {
    const e = this.exp();
    if (!e) return '';
    if (this.cfg().kind === 'main') return String(e.table.rows.find((x) => x['metrique'] === m)?.['unite'] ?? '');
    return unitOf(m) || (/Alerte→/.test(m) ? 'ms' : '');
  }

  private labels = computed(() => {
    const e = this.exp();
    return e ? [...new Set(e.table.rows.map((r) => String(r['label'])))] : [];
  });

  private bar(m: string) {
    const e = this.exp();
    if (!e || !e.x) return { categories: [] as string[], series: [] as BarSeries[] };
    const x = e.x;
    const cats = [...new Set(e.table.rows.map((r) => String(r[x])))];
    const series = this.labels().map((l) => ({
      key: l, name: SCENARIO_NAMES[l] ?? l, color: SCENARIO_COLORS[l] ?? 'var(--ink-3)',
      values: cats.map((c) => {
        const r = e.table.rows.find((q) => String(q['label']) === l && String(q[x]) === c);
        return (r?.[m] as number) ?? null;
      }),
    }));
    return { categories: cats, series };
  }

  private mainBars(m: string): BarSeries[] {
    const r = this.exp()?.table.rows.find((x) => x['metrique'] === m);
    return (['A', 'B', 'C'] as const).map((k) => ({
      key: k, name: SCENARIO_NAMES[k], color: SCENARIO_COLORS[k], values: [(r?.[`${k}_mediane`] as number) ?? null],
    }));
  }

  private lines(m: string): LineSeries[] {
    const e = this.exp();
    if (!e || !e.x) return [];
    const x = e.x;
    return this.labels().map((l) => ({
      key: l, name: SCENARIO_NAMES[l] ?? l, color: SCENARIO_COLORS[l] ?? 'var(--ink-3)',
      points: e.table.rows.filter((r) => String(r['label']) === l).map((r) => ({ x: Number(r[x]), y: r[m] as number })),
    }));
  }

  private hbars(m: string): HBarRow[] {
    const e = this.exp();
    if (!e) return [];
    const isKem = this.name() === 'kem_sig';
    return e.table.rows.map((r) => {
      const l = String(r['label']);
      const k = isKem ? 'C' : l[0];
      return { label: l, value: r[m] as number, color: SCENARIO_COLORS[k] ?? 'var(--ink-3)', group: isKem ? 'C · PQ avec edge' : SCENARIO_NAMES[k] };
    });
  }

  isLog(k: { m: string; log?: boolean }) { return this.logs()[k.m] ?? !!k.log; }
  setLog(m: string, v: boolean) { this.logs.update((o) => ({ ...o, [m]: v })); }

  protected readonly hbarLegend = computed(() =>
    this.name() === 'ablation'
      ? [{ name: 'B + une aide de l\'edge', color: SCENARIO_COLORS['B'] }, { name: 'C − une aide de l\'edge', color: SCENARIO_COLORS['C'] }]
      : []);

  constructor() {
    effect(() => {
      const n = this.name();
      this.api.dataVersion();
      this.exp.set(null);
      this.raw.set(null);
      this.error.set(null);
      this.api.experiment(n).subscribe({
        next: (e) => { this.exp.set(e); this.logs.set({}); },
        error: (err) => this.error.set(err?.error?.detail ?? 'Erreur de chargement'),
      });
    });
  }

  showRaw() {
    this.view.set('raw');
    if (!this.raw()) this.api.raw(this.name()).subscribe((t) => this.raw.set(t));
  }

  figUrl() {
    const e = this.exp();
    return e ? this.api.figureUrl(e.fig, this.api.dataVersion()) : '';
  }
}
