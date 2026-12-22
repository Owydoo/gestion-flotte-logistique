import { HttpClient } from '@angular/common/http';
import { Injectable, inject, signal } from '@angular/core';
import { TruckPosition } from './truck-position';

/** Holds the last known positions of the trucks, loaded from the back-end. */
@Injectable({ providedIn: 'root' })
export class TruckPositionsService {
  private readonly http = inject(HttpClient);

  private readonly _positions = signal<TruckPosition[]>([]);
  private readonly _error = signal<string | null>(null);

  readonly positions = this._positions.asReadonly();
  readonly error = this._error.asReadonly();

  load(): void {
    this.http.get<TruckPosition[]>('/api/tracking/positions').subscribe({
      next: (positions) => {
        this._positions.set(positions);
        this._error.set(null);
      },
      error: () => this._error.set('Impossible de charger les positions des camions.'),
    });
  }
}
