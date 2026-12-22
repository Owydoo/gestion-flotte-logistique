import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { TruckPosition } from './truck-position';
import { TruckPositionsService } from './truck-positions.service';

describe('TruckPositionsService', () => {
  let service: TruckPositionsService;
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    service = TestBed.inject(TruckPositionsService);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  it('loads the positions from the REST API into a signal', () => {
    const positions: TruckPosition[] = [
      { truckId: 'truck-001', latitude: 45.7578, longitude: 4.832, reportedAt: '2026-12-22T10:00:00Z' },
    ];

    service.load();
    http.expectOne('/api/tracking/positions').flush(positions);

    expect(service.positions()).toEqual(positions);
    expect(service.error()).toBeNull();
  });

  it('exposes an error when the API fails', () => {
    service.load();
    http.expectOne('/api/tracking/positions').flush('boom', { status: 500, statusText: 'Server Error' });

    expect(service.positions()).toEqual([]);
    expect(service.error()).not.toBeNull();
  });
});
