import { ChangeDetectionStrategy, Component, computed, input } from '@angular/core';
import { Row } from '../core/api.service';
import { fmt, niceTicks } from '../core/format';
import { ChartBase, TIP_STYLES, TIP_TEMPLATE } from './chart-base';

/**
 * Chronologie d'un capteur : température mesurée (courbe), limite d'alerte (tirets),
 * alertes (points orange) et transactions falsifiées (croix rouges).
 */
@Component({
  selector: 'app-timeline-chart',
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="legend">
      <span><i class="ln"></i>température mesurée</span>
      <span><i class="lim"></i>limite {{ fmt(limit()) }} °C</span>
      <span><i class="dot al"></i>alerte</span>
      <span><i class="x">✕</i>transaction falsifiée (rejetée)</span>
    </div>
    <svg [attr.width]="width()" [attr.height]="height()" role="img" aria-label="Chronologie de la température du capteur">
      <g class="grid">
        @for (t of g().yt; track t.v) { <line [attr.x1]="g().pl" [attr.x2]="g().xr" [attr.y1]="t.y" [attr.y2]="t.y"></line> }
      </g>
      <g class="axis">
        @for (t of g().yt; track t.v) { <text [attr.x]="g().pl - 8" [attr.y]="t.y + 4" text-anchor="end">{{ t.label }}</text> }
        @for (t of g().xt; track t.v) { <text [attr.x]="t.x" [attr.y]="height() - 26" text-anchor="middle">{{ t.label }}</text> }
        <text class="unit" [attr.x]="g().pl - 8" y="9" text-anchor="end">°C</text>
        <text class="unit" [attr.x]="(g().pl + g().xr) / 2" [attr.y]="height() - 6" text-anchor="middle">temps simulé (s)</text>
      </g>
      <rect [attr.x]="g().pl" [attr.y]="g().pt" [attr.width]="g().xr - g().pl" [attr.height]="Math.max(0, g().yl - g().pt)" class="hotzone"></rect>
      <line [attr.x1]="g().pl" [attr.x2]="g().xr" [attr.y1]="g().yl" [attr.y2]="g().yl" class="limit"></line>
      <path [attr.d]="g().d" class="tline"></path>
      @for (p of g().pts; track $index) {
        @if (p.kind === 'forged') {
          <g class="mk" (mousemove)="tipFor($event, p.r)" (mouseleave)="hideTip()">
            <circle [attr.cx]="p.x" [attr.cy]="p.y" r="9" class="hit"></circle>
            <path [attr.d]="'M' + (p.x - 5) + ',' + (p.y - 5) + 'l10,10m0,-10l-10,10'" class="xmark"></path>
          </g>
        } @else {
          <circle [attr.cx]="p.x" [attr.cy]="p.y" [attr.r]="p.kind === 'alert' ? 5 : 3" class="mk"
                  [class.al]="p.kind === 'alert'" (mousemove)="tipFor($event, p.r)" (mouseleave)="hideTip()"></circle>
        }
      }
    </svg>
    ${TIP_TEMPLATE}
  `,
  styles: [TIP_STYLES, `
    .legend { margin-bottom: 8px; }
    .legend .ln { width: 18px; border-top: 2px solid var(--sc-c); }
    .legend .lim { width: 18px; border-top: 2px dashed var(--orange-600); }
    .legend .dot { width: 9px; height: 9px; border-radius: 50%; background: var(--orange-500); }
    .legend .x { color: var(--critical); font-style: normal; font-weight: 700; }
    .tline { fill: none; stroke: var(--sc-c); stroke-width: 2; stroke-linejoin: round; }
    .limit { stroke: var(--orange-600); stroke-width: 1.5; stroke-dasharray: 6 4; }
    .hotzone { fill: var(--orange-100); opacity: .55; }
    .mk { fill: var(--sc-c); stroke: var(--surface); stroke-width: 1.5; cursor: pointer; }
    .mk.al { fill: var(--orange-500); }
    .hit { fill: transparent; stroke: none; }
    .xmark { stroke: var(--critical); stroke-width: 2.2; stroke-linecap: round; }
  `],
})
export class TimelineChart extends ChartBase {
  readonly rows = input.required<Row[]>();
  readonly limit = input(35);
  readonly height = input(300);
  protected readonly fmt = fmt;
  protected readonly Math = Math;

  protected readonly g = computed(() => {
    const W = this.width(), H = this.height();
    const pl = 46, pt = 20, pb = 44, xr = W - 12, y0 = H - pb;
    const rows = this.rows();
    const ts = rows.map((r) => Number(r['t_gen_s']));
    const Ts = rows.map((r) => Number(r['T'])).filter((v) => isFinite(v));
    const tmax = Math.max(1, ...ts);
    const yt = niceTicks(Math.min(...Ts, this.limit()) - 2, Math.max(...Ts, this.limit()) + 2, 5);
    const ylo = yt[0], yhi = yt[yt.length - 1];
    const X = (t: number) => pl + (t / tmax) * (xr - pl);
    const Y = (v: number) => y0 - ((v - ylo) / (yhi - ylo)) * (y0 - pt);
    const legit = rows.filter((r) => r['tkind'] !== 'forged');
    return {
      pl, pt, xr, yl: Y(this.limit()),
      yt: yt.map((v) => ({ v, y: Y(v), label: fmt(v) })),
      xt: niceTicks(0, tmax, 6).filter((v) => v <= tmax).map((v) => ({ v, x: X(v), label: fmt(v) })),
      d: legit.map((r, i) => `${i ? 'L' : 'M'}${X(Number(r['t_gen_s']))},${Y(Number(r['T']))}`).join(' '),
      pts: rows.map((r) => ({ x: X(Number(r['t_gen_s'])), y: Y(Number(r['T'])), kind: String(r['tkind']), r })),
    };
  });

  tipFor(ev: MouseEvent, r: Row) {
    const forged = r['tkind'] === 'forged';
    this.showTip(ev, `${r['dev']} · t = ${fmt(r['t_gen_s'])} s`, [
      { label: 'type', value: String(r['tkind']) },
      { label: 'T / H', value: `${fmt(r['T'])} °C · ${fmt(r['H'])} %` },
      ...(forged ? [{ color: 'var(--critical)', label: 'attaque', value: String(r['attack']) }] : []),
      { label: 'résultat', value: `${r['status']}${r['reason'] ? ' (' + r['reason'] + ')' : ''}` },
      { label: 'signature', value: String(r['sig'] ?? '') },
      ...(r['t_accept_ms'] != null ? [{ label: '→ registre', value: `${fmt(r['t_accept_ms'])} ms` }] : []),
    ]);
  }
}
