import { HttpClient } from '@angular/common/http';
import { DestroyRef, Injectable, computed, inject, signal } from '@angular/core';
import { Subscription, retry, timer } from 'rxjs';
import { EVENT_SOURCE_FACTORY, serverSentEvents } from './server-sent-events';
import { TruckPosition } from './truck-position';

export const POSITIONS_URL = '/api/tracking/positions';
export const POSITIONS_STREAM_URL = '/api/tracking/positions/stream';
export const POSITIONS_EVENT = 'positions';
export const RECONNECT_DELAY_MS = 3000;

/**
 * Holds the last known positions of the trucks: loaded once from the REST API, then kept up to date
 * by the SSE stream of the back-end, which sends about once per second the trucks that moved.
 */
@Injectable({ providedIn: 'root' })
export class TruckPositionsService {
  private readonly http = inject(HttpClient);
  private readonly createEventSource = inject(EVENT_SOURCE_FACTORY);

  private readonly byTruck = signal<ReadonlyMap<string, TruckPosition>>(new Map());
  private readonly _error = signal<string | null>(null);
  private readonly _live = signal(false);
  private stream: Subscription | null = null;

  readonly positions = computed(() => [...this.byTruck().values()]);
  readonly error = this._error.asReadonly();
  /** True while the real-time stream is connected. */
  readonly live = this._live.asReadonly();

  constructor() {
    inject(DestroyRef).onDestroy(() => this.stop());
  }

  /** Loads the positions, then follows the stream; reconnects (and reloads) after an interruption. */
  start(): void {
    if (this.stream) return;
    this.load();
    let interrupted = false;
    this.stream = serverSentEvents<TruckPosition[]>(
      this.createEventSource,
      POSITIONS_STREAM_URL,
      POSITIONS_EVENT,
    )
      .pipe(
        retry({
          delay: () => {
            interrupted = true;
            this._live.set(false);
            this._error.set('Connexion au suivi en temps réel perdue, reconnexion…');
            return timer(RECONNECT_DELAY_MS);
          },
        }),
      )
      .subscribe((event) => {
        if (event.type === 'open') {
          this._live.set(true);
          this._error.set(null);
          // Changes sent while disconnected are lost: reload the full state.
          if (interrupted) this.load();
          interrupted = false;
        } else {
          this.merge(event.data);
        }
      });
  }

  stop(): void {
    this.stream?.unsubscribe();
    this.stream = null;
    this._live.set(false);
  }

  load(): void {
    this.http.get<TruckPosition[]>(POSITIONS_URL).subscribe({
      next: (positions) => {
        this.merge(positions);
        this._error.set(null);
      },
      error: () => this._error.set('Impossible de charger les positions des camions.'),
    });
  }

  /** Keeps, for each truck, the most recent position (the REST answer may arrive after a stream update). */
  private merge(positions: readonly TruckPosition[]): void {
    if (positions.length === 0) return;
    this.byTruck.update((current) => {
      const next = new Map(current);
      for (const position of positions) {
        const known = next.get(position.truckId);
        if (!known || Date.parse(position.reportedAt) >= Date.parse(known.reportedAt)) {
          next.set(position.truckId, position);
        }
      }
      return next;
    });
  }
}
