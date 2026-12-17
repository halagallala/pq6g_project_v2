import { ChangeDetectionStrategy, Component, computed, effect, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { ApiService, Row, Table } from '../core/api.service';
import { SCENARIO_COLORS, fmt, pct } from '../core/format';
import { BarChart } from '../shared/bar-chart';

interface Metric { name: string; unit: string; A: number; B: number; C: number; }

const GROUPS: { title: string; test: (m: string) => boolean }[] = [
  { title: 'Alerte (dépassement de température)', test: (m) => m.startsWith('ALERTE') || m.startsWith("Nombre d'alertes") },
  { title: 'Sécurité', test: (m) => /Attaques|dont rejetées|invalides|valides rejetées/i.test(m) },
  { title: 'Latence & sessions', test: (m) => /Latence|Ouverture|sessions|Débit/.test(m) },
  { title: 'Calcul (CPU)', test: (m) => /Signature|Traitement|Vérification|CPU|Audit/.test(m) },
  { title: 'Communication & registre', test: (m) => /Octets|Paquets|Retransmissions|Croissance/.test(m) },
  { title: 'Mémoire & énergie', test: (m) => /Objets|Tampons|Mémoire|Énergie/.test(m) },
];

@Component({
  selector: 'app-overview',
  imports: [BarChart, RouterLink],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './overview.html',
  styleUrl: './overview.scss',
})
export class Overview {
  private api = inject(ApiService);
  protected readonly table = signal<Table | null>(null);
  protected readonly error = signal<string | null>(null);
  protected readonly fmt = fmt;
  protected readonly pct = pct;
  protected readonly colors = SCENARIO_COLORS;

  protected readonly scenarios = [
    { k: 'A', name: 'Classique', crypto: 'ECDSA-P256 · ECDH-P256', edge: "L'edge assiste — référence d'aujourd'hui", sig: '64 o' },
    { k: 'B', name: 'Post-quantique, edge relais', crypto: 'ML-DSA-44 · ML-KEM-768', edge: "L'edge déchiffre et transmet sans vérifier ; un handshake par transaction", sig: '2 420 o' },
    { k: 'C', name: 'Post-quantique, edge assistant', crypto: 'ML-DSA-44 · ML-KEM-768', edge: 'Pré-vérification, sessions réutilisées, cache de clés, lots, priorité aux alertes', sig: '2 420 o' },
  ];

  protected readonly metrics = computed<Metric[]>(() => {
    const t = this.table();
    if (!t) return [];
    return t.rows.map((r: Row) => ({
      name: String(r['metrique']), unit: String(r['unite'] ?? ''),
      A: r['A_mediane'] as number, B: r['B_mediane'] as number, C: r['C_mediane'] as number,
    }));
  });

  protected readonly groups = computed(() => {
    const ms = this.metrics();
    const used = new Set<Metric>();
    const out = GROUPS.map((g) => {
      const items = ms.filter((m) => !used.has(m) && g.test(m.name));
      items.forEach((m) => used.add(m));
      return { title: g.title, items };
    });
    const rest = ms.filter((m) => !used.has(m));
    if (rest.length) out.push({ title: 'Autres', items: rest });
    return out.filter((g) => g.items.length);
  });

  private find(prefix: string): Metric | undefined {
    return this.metrics().find((m) => m.name.startsWith(prefix));
  }

  protected readonly kpis = computed(() => {
    const alert = this.find('ALERTE : délai dépassement → acceptation');
    const inv = this.find('Transactions invalides ACCEPTÉES');
    const att = this.find('Attaques ciblées');
    const rej = this.find('… dont rejetées');
    const radio = this.find('Octets radio totaux');
    const sess = this.find('Nombre de sessions');
    const energy = this.find('Énergie appareil');
    const deliv = this.find('ALERTE : part des alertes');
    return { alert, inv, att, rej, radio, sess, energy, deliv };
  });

  protected readonly minis = computed(() => {
    const defs: [string, string, string][] = [
      ['ALERTE : délai dépassement → acceptation', 'Délai alerte → registre (médiane)', 'ms'],
      ['Octets radio totaux', 'Octets radio par transaction', 'octets'],
      ['CPU appareil par transaction', 'CPU du capteur par transaction', 'ms'],
      ['Énergie appareil', 'Énergie du capteur par transaction (modèle)', 'mJ'],
    ];
    return defs.map(([p, title, unit]) => {
      const m = this.find(p);
      return {
        title, unit,
        series: (['A', 'B', 'C'] as const).map((k) => ({ key: k, name: k, color: SCENARIO_COLORS[k], values: [m ? m[k] : null] })),
      };
    });
  });

  constructor() {
    effect(() => {
      this.api.dataVersion();
      this.api.summary().subscribe({
        next: (t) => { this.table.set(t); this.error.set(null); },
        error: (e) => this.error.set(e?.error?.detail ?? 'API injoignable'),
      });
    });
  }

  delta(a: number, b: number) {
    if (!isFinite(a) || !isFinite(b) || a === 0) return null;
    return (b - a) / Math.abs(a);
  }

  /** Une baisse est une amélioration pour les coûts, sauf pour débit / parts / nombres d'alertes. */
  goodWhenUp(name: string) {
    return /Débit|part des|Part des|dont rejetées/.test(name);
  }

  deltaClass(m: Metric, a: number, b: number) {
    const d = this.delta(a, b);
    if (d === null || Math.abs(d) < 0.02) return 'flat';
    const better = this.goodWhenUp(m.name) ? d > 0 : d < 0;
    return better ? 'better' : 'worse';
  }

  updated() {
    const t = this.table();
    return t ? new Date(t.mtime * 1000).toLocaleString('fr-FR') : '';
  }
}
