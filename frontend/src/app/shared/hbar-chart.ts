import { ChangeDetectionStrategy, Component, computed, input, signal } from '@angular/core';
import { fmt, niceTicks } from '../core/format';
import { ChartBase, TIP_STYLES, TIP_TEMPLATE } from './chart-base';

export interface HBarRow {
  label: string;
  value: number | null;
  color: string;
  group?: string;
}

/** Barres horizontales : une ligne par configuration (ablation, ML-KEM × ML-DSA, primitives…). */
@Component({
  selector: 'app-hbar-chart',
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    @if (legend().length) {
      <div class="legend">
        @for (l of legend(); track l.name) {
          <span><i class="sc-dot" [style.background]="l.color"></i>{{ l.name }}</span>
        }
      </div>
    }
    <svg [attr.width]="width()" [attr.height]="geo().H" role="img" [attr.aria-label]="ariaLabel()">
      <g class="grid">
        @for (t of geo().ticks; track t.v) {
          <line [attr.x1]="t.x" [attr.x2]="t.x" y1="4" [attr.y2]="geo().H - 24"></line>
        }
      </g>
      <g class="axis">
        @for (t of geo().ticks; track t.v) {
          <text [attr.x]="t.x" [attr.y]="geo().H - 6" text-anchor="middle">{{ t.label }}</text>
        }
        <text class="unit" [attr.x]="width() - 4" [attr.y]="geo().H - 6" text-anchor="end">{{ unit() }}</text>
      </g>
      @for (r of geo().rows; track r.label; let i = $index) {
        <g (mousemove)="onHover($event, i)" (mouseleave)="onLeave()" class="row" [class.dim]="hover() !== null && hover() !== i">
          <rect class="hit" x="0" [attr.y]="r.y - 4" [attr.width]="width()" [attr.height]="geo().rh"></rect>
          <text class="lab" [attr.x]="geo().pl - 10" [attr.y]="r.y + geo().bh / 2 + 4" text-anchor="end">{{ r.label }}</text>
          <path [attr.d]="r.d" [attr.fill]="r.color"></path>
          <text class="val" [attr.x]="r.end + 6" [attr.y]="r.y + geo().bh / 2 + 4">{{ r.text }}</text>
        </g>
      }
      <line class="base" [attr.x1]="geo().pl" [attr.x2]="geo().pl" y1="4" [attr.y2]="geo().H - 24"></line>
    </svg>
    ${TIP_TEMPLATE}
  `,
  styles: [TIP_STYLES, `
    .legend { margin-bottom: 8px; }
    .lab { font-size: 12px; fill: var(--ink); font-weight: 550; }
    .val { font-size: 11.5px; fill: var(--ink-2); font-variant-numeric: tabular-nums; }
    .hit { fill: transparent; }
    .row { transition: opacity .15s; cursor: default; }
    .row.dim { opacity: .4; }`],
})
export class HBarChart extends ChartBase {
  readonly rows = input.required<HBarRow[]>();
  readonly unit = input('');
  readonly labelWidth = input(140);
  readonly legend = input<{ name: string; color: string }[]>([]);
  readonly ariaLabel = input('graphique en barres horizontales');
  protected readonly hover = signal<number | null>(null);

  protected readonly geo = computed(() => {
    const W = this.width();
    const rows = this.rows();
    const pl = this.labelWidth(), pr = 70;
    const bh = 18, rh = 28;
    const H = rows.length * rh + 30;
    const vals = rows.map((r) => r.value).filter((v): v is number => v !== null && isFinite(v));
    const ticks = niceTicks(0, Math.max(...vals, 0) || 1, 4);
    const top = ticks[ticks.length - 1];
    const X = (v: number) => pl + (v / top) * (W - pl - pr);
    return {
      H, pl, bh, rh,
      ticks: ticks.map((v) => ({ v, x: X(v), label: fmt(v) })),
      rows: rows.map((r, i) => {
        const y = 8 + i * rh;
        const end = r.value === null ? pl : X(Math.max(0, r.value));
        const w = end - pl;
        const rr = Math.min(4, w / 2);
        const d = w <= 0 ? '' :
          `M${pl},${y} H${end - rr} Q${end},${y} ${end},${y + rr} V${y + bh - rr} Q${end},${y + bh} ${end - rr},${y + bh} H${pl} Z`;
        return { ...r, y, end, d, text: r.value === null ? '—' : fmt(r.value) };
      }),
    };
  });

  onHover(ev: MouseEvent, i: number) {
    this.hover.set(i);
    const r = this.rows()[i];
    this.showTip(ev, r.label, [{ color: r.color, label: r.group ?? 'valeur', value: `${fmt(r.value)} ${this.unit()}` }]);
  }

  onLeave() {
    this.hover.set(null);
    this.hideTip();
  }
}
