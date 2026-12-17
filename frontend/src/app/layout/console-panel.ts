import { ChangeDetectionStrategy, Component, ElementRef, computed, effect, inject, signal, viewChild } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { ApiService, CommandSpec } from '../core/api.service';
import { ConsoleLine, ConsoleService } from '../core/console.service';

/**
 * Panneau « terminal » en bas de page, à la manière de VS Code :
 * affiche en direct ce qui se passe côté backend (scripts Python, requêtes HTTP, système)
 * et accepte des commandes (help, run …, stop, clear).
 */
@Component({
  selector: 'app-console-panel',
  imports: [FormsModule],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <section class="panel" [class.closed]="!c.open()" [style.height.px]="c.open() ? height() : 38">
      @if (c.open()) { <div class="resizer" (mousedown)="startResize($event)" title="Redimensionner"></div> }
      <header>
        <nav class="ptabs">
          @for (t of tabs; track t.id) {
            <button [class.active]="tab() === t.id" (click)="tab.set(t.id); c.open.set(true)">{{ t.label }}
              @if (t.id === 'problems' && problems() > 0) { <span class="badge">{{ problems() }}</span> }
            </button>
          }
        </nav>
        <div class="status">
          @if (c.running(); as j) {
            <span class="run"><i class="spin"></i>{{ j.cmdline }}</span>
            <button class="ib" (click)="c.stop()" title="Arrêter la commande">■ Arrêter</button>
          } @else {
            <span class="idle">prêt</span>
          }
          <span class="conn" [class.on]="c.connected()" [title]="c.connected() ? 'flux SSE connecté' : 'backend injoignable'">
            ● {{ c.connected() ? 'connecté' : 'hors ligne' }}
          </span>
        </div>
        <div class="tools">
          <label class="auto"><input type="checkbox" [(ngModel)]="autoscroll"> défilement auto</label>
          <button class="ib" (click)="c.clear()" title="Effacer la console" aria-label="Effacer la console">
            <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13M10 11v6M14 11v6"/></svg>
          </button>
          <button class="ib" (click)="c.toggle()" [title]="c.open() ? 'Réduire' : 'Ouvrir'">
            {{ c.open() ? '▾' : '▴' }}
            @if (!c.open() && c.unread() > 0) { <span class="badge">{{ c.unread() }}</span> }
          </button>
        </div>
      </header>

      @if (c.open()) {
        <div class="body" #body (scroll)="onScroll()">
          @for (l of visible(); track l.seq) {
            <div class="ln {{ l.stream }}">
              <span class="ts">{{ time(l.ts) }}</span>
              @if (l.stream === 'cmd') { <span class="prompt">pq6g@edge:~/pq6g_project$</span> }
              @else if (l.stream === 'http') { <span class="tag">http</span> }
              @else if (l.stream === 'system') { <span class="tag sys">api</span> }
              <span class="tx">{{ l.stream === 'cmd' ? l.text.replace('$ ', '') : l.text }}</span>
            </div>
          } @empty {
            <div class="ln system"><span class="tx">Console vide. Tapez « help » ci-dessous, ou lancez une commande depuis le Laboratoire.</span></div>
          }
        </div>
        <form class="input" (submit)="submit($event)">
          <span class="prompt">pq6g&gt;</span>
          <input [(ngModel)]="cmd" name="cmd" autocomplete="off" spellcheck="false"
                 placeholder="help · run trace devices=10 network=nb_iot · run tests · stop · clear"
                 (keydown.arrowup)="histNav(-1, $event)" (keydown.arrowdown)="histNav(1, $event)" (keydown.tab)="complete($event)">
        </form>
      }
    </section>
  `,
  styleUrl: './console-panel.scss',
})
export class ConsolePanel {
  protected readonly c = inject(ConsoleService);
  private api = inject(ApiService);
  private body = viewChild<ElementRef<HTMLElement>>('body');

  protected readonly tabs = [
    { id: 'terminal', label: 'TERMINAL' },
    { id: 'output', label: 'SORTIE DES SCRIPTS' },
    { id: 'http', label: 'REQUÊTES API' },
    { id: 'problems', label: 'PROBLÈMES' },
  ] as const;
  protected readonly tab = signal<'terminal' | 'output' | 'http' | 'problems'>('terminal');
  protected readonly height = signal(260);
  protected autoscroll = true;
  protected cmd = '';
  private history: string[] = [];
  private hIdx = 0;
  private commands: Record<string, CommandSpec> = {};

  protected readonly problems = computed(() => this.c.lines().filter((l) => this.isProblem(l)).length);

  protected readonly visible = computed(() => {
    const lines = this.c.lines();
    switch (this.tab()) {
      case 'output': return lines.filter((l) => ['stdout', 'stderr', 'cmd', 'exit'].includes(l.stream));
      case 'http': return lines.filter((l) => l.stream === 'http');
      case 'problems': return lines.filter((l) => this.isProblem(l));
      default: return lines;
    }
  });

  constructor() {
    this.api.meta().subscribe((m) => (this.commands = m.commands));
    effect(() => {
      this.visible();
      if (this.autoscroll) queueMicrotask(() => {
        const el = this.body()?.nativeElement;
        if (el) el.scrollTop = el.scrollHeight;
      });
    });
  }

  private isProblem(l: ConsoleLine) {
    return l.stream === 'stderr' && !/faulthandler|^\s*$/.test(l.text)
      || (l.stream === 'exit' && /failed|stopped/.test(l.text))
      || /Traceback|Error|FAILED|ACCEPTÉES \(doit être 0\) : [1-9]/.test(l.text);
  }

  time(ts: number) {
    return new Date(ts * 1000).toLocaleTimeString('fr-FR', { hour12: false });
  }

  onScroll() {
    const el = this.body()?.nativeElement;
    if (el) this.autoscroll = el.scrollHeight - el.scrollTop - el.clientHeight < 30;
  }

  startResize(ev: MouseEvent) {
    ev.preventDefault();
    const y0 = ev.clientY, h0 = this.height();
    const move = (e: MouseEvent) => this.height.set(Math.min(window.innerHeight * 0.8, Math.max(120, h0 + y0 - e.clientY)));
    const up = () => { window.removeEventListener('mousemove', move); window.removeEventListener('mouseup', up); };
    window.addEventListener('mousemove', move);
    window.addEventListener('mouseup', up);
  }

  histNav(d: number, ev: Event) {
    ev.preventDefault();
    if (!this.history.length) return;
    this.hIdx = Math.max(0, Math.min(this.history.length, this.hIdx + d));
    this.cmd = this.history[this.hIdx] ?? '';
  }

  complete(ev: Event) {
    ev.preventDefault();
    const parts = this.cmd.split(/\s+/);
    if (parts[0] === 'run' && parts.length === 2) {
      const m = Object.keys(this.commands).filter((k) => k.startsWith(parts[1]));
      if (m.length === 1) this.cmd = `run ${m[0]} `;
      else if (m.length) this.c.local(m.join('   '), 'system');
    } else if (parts.length === 1) {
      const m = ['help', 'run', 'stop', 'clear', 'jobs'].filter((k) => k.startsWith(parts[0]));
      if (m.length === 1) this.cmd = m[0] + ' ';
    }
  }

  submit(ev: Event) {
    ev.preventDefault();
    const line = this.cmd.trim();
    this.cmd = '';
    if (!line) return;
    this.history.push(line);
    this.hIdx = this.history.length;
    this.tab.set('terminal');
    this.c.local(`pq6g> ${line}`, 'cmd');
    const [verb, name, ...rest] = line.split(/\s+/);
    if (verb === 'clear') return this.c.clear();
    if (verb === 'stop') return this.c.stop();
    if (verb === 'jobs') {
      const js = this.c.jobs();
      if (!js.length) this.c.local('aucune commande lancée');
      js.slice(0, 10).forEach((j) => this.c.local(`${j.id}  ${j.status.padEnd(8)} ${j.cmdline}`));
      return;
    }
    if (verb === 'help' || !verb) {
      this.c.local('Commandes : run <nom> [clé=valeur …] · stop · jobs · clear · help');
      for (const [k, s] of Object.entries(this.commands)) {
        const ps = Object.entries(s.params).map(([p, d]) => `${p}=${d.choices ? d.choices.join('|') : d.type}`).join(' ');
        this.c.local(`  ${k.padEnd(11)} ${s.title} — ${s.desc}${ps ? '   [' + ps + ']' : ''}`);
      }
      return;
    }
    if (verb === 'run' && name) {
      const spec = this.commands[name];
      if (!spec) return this.c.local(`commande inconnue : ${name} (tapez help)`, 'stderr');
      const args: Record<string, unknown> = {};
      for (const kv of rest) {
        const [k, v] = kv.split('=');
        const p = spec.params[k];
        if (!p) return this.c.local(`paramètre inconnu : ${k}`, 'stderr');
        args[k] = p.type === 'bool' ? v !== 'false' && v !== '0' : p.type === 'int' || p.type === 'float' ? Number(v) : v;
      }
      return this.c.run(name, args);
    }
    this.c.local(`commande non reconnue : ${verb} (tapez help)`, 'stderr');
  }
}
