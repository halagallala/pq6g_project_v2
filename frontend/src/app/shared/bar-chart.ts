import { ChangeDetectionStrategy, Component, computed, input, signal } from '@angular/core';
import { fmt, niceTicks } from '../core/format';
import { ChartBase, TIP_STYLES, TIP_TEMPLATE } from './chart-base';

export interface BarSeries {
  key: string;
  name: string;
  color: string;
  values: (number | null)[];
}

/** Barres groupées verticales : une catégorie par groupe, une barre par série (A/B/C). */
@Component({
  selector: 'app-bar-chart',
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    @if (showLegend() && series().length > 1) {
      <div class="legend">
        @for (s of series(); track s.key) {
          <span><i class="sc-dot" [style.background]="s.color"></i>{{ s.name }}</span>
        }
      </div>
    }
    <svg [attr.width]="width()" [attr.height]="height()" role="img" [attr.aria-label]="ariaLabel()">
      <g class="grid">
        @for (t of geo().ticks; track t.v) {
          <line [attr.x1]="geo().pl" [attr.x2]="width() - 8" [attr.y1]="t.y" [attr.y2]="t.y"></line>
        }
      </g>
      <g class="axis">
        @for (t of geo().ticks; track t.v) {
          <text [attr.x]="geo().pl - 8" [attr.y]="t.y + 4" text-anchor="end">{{ t.label }}</text>
        }
        <text class="unit" [attr.x]="geo().pl - 8" y="10" text-anchor="end">{{ unit() }}</text>
        @for (c of geo().cats; track c.label) {
          <text [attr.x]="c.cx" [attr.y]="height() - 10" text-anchor="middle">{{ c.label }}</text>
        }
      </g>
      @for (b of geo().bars; track b.id) {
        <path [attr.d]="b.d" [attr.fill]="b.color" class="bar"
              [class.dim]="hover() !== null && hover() !== b.cat"></path>
      }
      <line class="base" [attr.x1]="geo().pl" [attr.x2]="width() - 8" [attr.y1]="geo().y0" [attr.y2]="geo().y0"></line>
      @for (c of geo().cats; track c.label; let i = $index) {
        <rect class="hit" [attr.x]="c.x" [attr.y]="0" [attr.width]="c.w" [attr.height]="geo().y0"
              (mousemove)="onHover($event, i)" (mouseleave)="onLeave()"></rect>
      }
    </svg>
    ${TIP_TEMPLATE}
  `,
  styles: [
    TIP_STYLES,
    `.legend { margin-bottom: 8px; }
     .bar { transition: opacity .15s; }
     .bar.dim { opacity: .35; }
     .hit { fill: transparent; cursor: crosshair; }`,
  ],
})
export class BarChart extends ChartBase {
  readonly categories = input.required<string[]>();
  readonly series = input.required<BarSeries[]>();
  readonly unit = input('');
  readonly showLegend = input(true);
  readonly logY = input(false);
  readonly height = input(280);
  readonly ariaLabel = input('graphique en barres');

  protected readonly hover = signal<number | null>(null);

  protected readonly geo = computed(() => {
    const W = this.width();
    const H = this.height();
    const pl = 56, pt = 18, pb = 30;
    const y0 = H - pb;
    const cats = this.categories();
    const ser = this.series();
    const all = ser.flatMap((s) => s.values).filter((v): v is number => v !== null && isFinite(v));
    const log = this.logY() && all.length > 0 && all.every((v) => v > 0);
    let tv: number[];
    let y: (v: number) => number;
    if (log) {
      const lo = Math.floor(Math.log10(Math.min(...all))), hi = Math.ceil(Math.log10(Math.max(...all)));
      tv = [];
      for (let e = lo; e <= Math.max(hi, lo + 1); e++) tv.push(Math.pow(10, e));
      const a = Math.log10(tv[0]), b = Math.log10(tv[tv.length - 1]);
      y = (v: number) => y0 - ((Math.log10(Math.max(v, tv[0])) - a) / (b - a)) * (y0 - pt);
    } else {
      tv = niceTicks(Math.min(0, ...all), Math.max(0, ...all) || 1, 5);
      const t1 = tv[tv.length - 1], t0 = tv[0];
      y = (v: number) => y0 - ((v - t0) / (t1 - t0)) * (y0 - pt);
    }
    const bot = tv[0];
    const cw = (W - pl - 8) / Math.max(1, cats.length);
    const groupW = Math.min(cw * 0.78, ser.length * 46);
    const gap = 2;
    const bw = (groupW - gap * (ser.length - 1)) / Math.max(1, ser.length);
    const bars: { id: string; d: string; color: string; cat: number }[] = [];
    cats.forEach((_, ci) => {
      const gx = pl + ci * cw + (cw - groupW) / 2;
      ser.forEach((s, si) => {
        const v = s.values[ci];
        if (v === null || v === undefined || !isFinite(v)) return;
        const x = gx + si * (bw + gap);
        const yv = y(v), yb = log ? y0 : y(Math.max(0, bot));
        const h = Math.abs(yb - yv);
        const r = Math.min(4, bw / 2, h);
        const top = Math.min(yv, yb);
        const d = v >= 0
          ? `M${x},${yb} V${top + r} Q${x},${top} ${x + r},${top} H${x + bw - r} Q${x + bw},${top} ${x + bw},${top + r} V${yb} Z`
          : `M${x},${yb} H${x + bw} V${yv - r} Q${x + bw},${yv} ${x + bw - r},${yv} H${x + r} Q${x},${yv} ${x},${yv - r} Z`;
        bars.push({ id: `${ci}-${s.key}`, d, color: s.color, cat: ci });
      });
    });
    return {
      pl, y0,
      ticks: tv.map((v) => ({ v, y: y(v), label: fmt(v) })),
      cats: cats.map((label, i) => ({ label, x: pl + i * cw, w: cw, cx: pl + i * cw + cw / 2 })),
      bars,
    };
  });

  onHover(ev: MouseEvent, i: number) {
    this.hover.set(i);
    const u = this.unit();
    this.showTip(ev, this.categories()[i], this.series().map((s) => ({
      color: s.color, label: s.name, value: s.values[i] === null ? '—' : `${fmt(s.values[i])} ${u}`,
    })));
  }

  onLeave() {
    this.hover.set(null);
    this.hideTip();
  }
}
