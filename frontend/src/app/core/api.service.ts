import { HttpClient } from '@angular/common/http';
import { Injectable, inject, signal } from '@angular/core';
import { Observable } from 'rxjs';

export type Row = Record<string, string | number | null>;

export interface Table {
  file: string;
  columns: string[];
  rows: Row[];
  mtime: number;
}

export interface ParamSpec {
  type: 'int' | 'float' | 'bool' | 'choice';
  min?: number;
  max?: number;
  choices?: string[];
  default: string | number | boolean;
  flag: string;
}

export interface CommandSpec {
  title: string;
  desc: string;
  params: Record<string, ParamSpec>;
  refresh: boolean;
}

export interface ExperimentMeta {
  title: string;
  question: string;
  x: string | null;
  fig: string;
}

export interface Meta {
  scenarios: Record<string, { label: string; name: string; crypto: string; edge: string }>;
  experiments: Record<string, ExperimentMeta>;
  commands: Record<string, CommandSpec>;
}

export interface Experiment extends ExperimentMeta {
  name: string;
  table: Table;
}

export interface TraceStats {
  legit: number;
  alerts: number;
  forged: number;
  committed: number;
  forged_rejected: number;
  forged_accepted: number;
  rejected_edge: number;
  rejected_ledger: number;
  blocks: number;
  devices: string[];
  alert_accept_p50_ms: number | null;
  reasons: Record<string, number>;
  attacks: Record<string, { n: number; rejected: number; edge: number; ledger: number }>;
}

export interface Trace extends Table {
  stats: TraceStats;
}

export interface Job {
  id: string;
  command: string;
  cmdline: string;
  status: 'running' | 'done' | 'failed' | 'stopped';
  returncode: number | null;
  started: number;
  ended: number | null;
  refresh: boolean;
}

export interface Health {
  status: string;
  python: string;
  pq_backend: string;
  root: string;
  results: boolean;
}

/** Accès au backend FastAPI (api/server.py), servi via le proxy /api en développement. */
@Injectable({ providedIn: 'root' })
export class ApiService {
  private http = inject(HttpClient);

  /** Incrémenté quand une commande qui régénère des résultats se termine : les pages se rechargent. */
  readonly dataVersion = signal(0);

  bumpData() {
    this.dataVersion.update((v) => v + 1);
  }

  health(): Observable<Health> {
    return this.http.get<Health>('/api/health');
  }
  meta(): Observable<Meta> {
    return this.http.get<Meta>('/api/meta');
  }
  summary(): Observable<Table> {
    return this.http.get<Table>('/api/summary');
  }
  experiment(name: string): Observable<Experiment> {
    return this.http.get<Experiment>(`/api/experiments/${name}`);
  }
  raw(name: string): Observable<Table> {
    return this.http.get<Table>(`/api/raw/${name}`);
  }
  primitives(): Observable<Table> {
    return this.http.get<Table>('/api/primitives');
  }
  trace(label: string): Observable<Trace> {
    return this.http.get<Trace>(`/api/traces/${label}`);
  }
  figureUrl(file: string, v = 0): string {
    return `/api/figures/${file}?v=${v}`;
  }
  jobs(): Observable<Job[]> {
    return this.http.get<Job[]>('/api/jobs');
  }
  startJob(command: string, args: Record<string, unknown>): Observable<Job> {
    return this.http.post<Job>('/api/jobs', { command, args });
  }
  stopJob(id: string): Observable<Job> {
    return this.http.delete<Job>(`/api/jobs/${id}`);
  }
  clearConsole(): Observable<unknown> {
    return this.http.post('/api/console/clear', {});
  }
}
