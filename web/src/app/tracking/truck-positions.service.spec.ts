import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { FakeEventSource } from '../../testing/fake-event-source';
import { EVENT_SOURCE_FACTORY } from './server-sent-events';
import { TruckPosition } from './truck-position';
import {
  POSITIONS_EVENT,
  POSITIONS_STREAM_URL,
  POSITIONS_URL,
  RECONNECT_DELAY_MS,
  TruckPositionsService,
} from './truck-positions.service';

const LYON: TruckPosition = {
  truckId: 'truck-001',
  latitude: 45.7578,
  longitude: 4.832,
  reportedAt: '2026-12-22T10:00:00Z',
};
const ON_THE_ROAD: TruckPosition = {
  truckId: 'truck-001',
  latitude: 45.7,
  longitude: 4.9,
  reportedAt: '2026-12-22T10:00:01Z',
};
const OTHER_TRUCK: TruckPosition = {
  truckId: 'truck-002',
  latitude: 48.8566,
  longitude: 2.3522,
  reportedAt: '2026-12-22T10:00:01Z',
};

describe('TruckPositionsService', () => {
  let service: TruckPositionsService;
  let http: HttpTestingController;

  beforeEach(() => {
    FakeEventSource.reset();
    TestBed.configureTestingModule({
      providers: [
        provideHttpClient(),
        provideHttpClientTesting(),
        { provide: EVENT_SOURCE_FACTORY, useValue: FakeEventSource.create },
      ],
    });
    service = TestBed.inject(TruckPositionsService);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => {
    vi.useRealTimers();
    http.verify();
  });

  it('loads the positions from the REST API into a signal', () => {
    service.load();
    http.expectOne(POSITIONS_URL).flush([LYON]);

    expect(service.positions()).toEqual([LYON]);
    expect(service.error()).toBeNull();
  });

  it('exposes an error when the API fails', () => {
    service.load();
    http.expectOne(POSITIONS_URL).flush('boom', { status: 500, statusText: 'Server Error' });

    expect(service.positions()).toEqual([]);
    expect(service.error()).not.toBeNull();
  });

  describe('real-time stream', () => {
    beforeEach(() => {
      service.start();
      http.expectOne(POSITIONS_URL).flush([LYON]);
    });

    it('subscribes to the SSE stream of the back-end', () => {
      expect(FakeEventSource.instances).toHaveLength(1);
      expect(FakeEventSource.latest().url).toBe(POSITIONS_STREAM_URL);

      FakeEventSource.latest().open();

      expect(service.live()).toBe(true);
    });

    it('moves the trucks of each update and keeps the others', () => {
      FakeEventSource.latest().open();
      FakeEventSource.latest().emit(POSITIONS_EVENT, [OTHER_TRUCK]);
      FakeEventSource.latest().emit(POSITIONS_EVENT, [ON_THE_ROAD]);

      expect(service.positions()).toEqual([ON_THE_ROAD, OTHER_TRUCK]);
    });

    it('ignores a position older than the known one', () => {
      FakeEventSource.latest().emit(POSITIONS_EVENT, [ON_THE_ROAD]);
      FakeEventSource.latest().emit(POSITIONS_EVENT, [LYON]);

      expect(service.positions()).toEqual([ON_THE_ROAD]);
    });

    it('keeps a stream update received before the REST answer', () => {
      service.load();
      FakeEventSource.latest().emit(POSITIONS_EVENT, [ON_THE_ROAD]);
      http.expectOne(POSITIONS_URL).flush([LYON]);

      expect(service.positions()).toEqual([ON_THE_ROAD]);
    });

    it('reconnects after an interruption, then reloads the positions', () => {
      vi.useFakeTimers();
      const first = FakeEventSource.latest();
      first.open();

      first.fail();

      expect(first.closed).toBe(true);
      expect(service.live()).toBe(false);
      expect(service.error()).not.toBeNull();
      vi.advanceTimersByTime(RECONNECT_DELAY_MS - 1);
      expect(FakeEventSource.instances).toHaveLength(1);

      vi.advanceTimersByTime(1);
      expect(FakeEventSource.instances).toHaveLength(2);
      const second = FakeEventSource.latest();
      second.open();
      http.expectOne(POSITIONS_URL).flush([ON_THE_ROAD]);
      second.emit(POSITIONS_EVENT, [OTHER_TRUCK]);

      expect(service.live()).toBe(true);
      expect(service.error()).toBeNull();
      expect(service.positions()).toEqual([ON_THE_ROAD, OTHER_TRUCK]);
    });

    it('keeps retrying while the back-end is down', () => {
      vi.useFakeTimers();
      FakeEventSource.latest().fail();
      vi.advanceTimersByTime(RECONNECT_DELAY_MS);
      FakeEventSource.latest().fail();
      vi.advanceTimersByTime(RECONNECT_DELAY_MS);

      expect(FakeEventSource.instances).toHaveLength(3);
      expect(FakeEventSource.instances.slice(0, 2).every((source) => source.closed)).toBe(true);
    });

    it('closes the stream when stopped', () => {
      service.stop();

      expect(FakeEventSource.latest().closed).toBe(true);
      expect(service.live()).toBe(false);
    });
  });
});
