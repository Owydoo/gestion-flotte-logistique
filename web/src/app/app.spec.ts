import { Component, input } from '@angular/core';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { FakeEventSource } from '../testing/fake-event-source';
import { App } from './app';
import { FleetMap } from './map/fleet-map';
import { EVENT_SOURCE_FACTORY } from './tracking/server-sent-events';
import { TruckPosition } from './tracking/truck-position';

/** Replaces the real map: WebGL is not available in the test environment. */
@Component({ selector: 'app-fleet-map', template: '' })
class FleetMapStub {
  readonly positions = input<readonly TruckPosition[]>([]);
}

describe('App', () => {
  beforeEach(async () => {
    FakeEventSource.reset();
    await TestBed.configureTestingModule({
      imports: [App],
      providers: [
        provideHttpClient(),
        provideHttpClientTesting(),
        { provide: EVENT_SOURCE_FACTORY, useValue: FakeEventSource.create },
      ],
    })
      .overrideComponent(App, { remove: { imports: [FleetMap] }, add: { imports: [FleetMapStub] } })
      .compileComponents();
  });

  it('loads the truck positions at startup and passes them to the map', async () => {
    const fixture = TestBed.createComponent(App);
    fixture.detectChanges();

    TestBed.inject(HttpTestingController)
      .expectOne('/api/tracking/positions')
      .flush([
        {
          truckId: 'truck-001',
          latitude: 45.7578,
          longitude: 4.832,
          reportedAt: '2026-12-22T10:00:00Z',
        },
      ]);
    await fixture.whenStable();

    const compiled = fixture.nativeElement as HTMLElement;
    expect(compiled.querySelector('.count')?.textContent).toContain('1 camion');
    const map = fixture.debugElement.children.find(
      (el) => el.componentInstance instanceof FleetMapStub,
    );
    expect(map?.componentInstance.positions()).toHaveLength(1);
  });

  it('moves the truck on the map when the stream sends a new position', async () => {
    const fixture = TestBed.createComponent(App);
    fixture.detectChanges();
    TestBed.inject(HttpTestingController)
      .expectOne('/api/tracking/positions')
      .flush([
        {
          truckId: 'truck-001',
          latitude: 45.7578,
          longitude: 4.832,
          reportedAt: '2026-12-22T10:00:00Z',
        },
      ]);

    FakeEventSource.latest().open();
    FakeEventSource.latest().emit('positions', [
      { truckId: 'truck-001', latitude: 45.7, longitude: 4.9, reportedAt: '2026-12-22T10:00:01Z' },
    ]);
    await fixture.whenStable();

    const compiled = fixture.nativeElement as HTMLElement;
    expect(compiled.querySelector('.live')?.textContent).toContain('En direct');
    const map = fixture.debugElement.children.find(
      (el) => el.componentInstance instanceof FleetMapStub,
    );
    expect(map?.componentInstance.positions()).toEqual([
      { truckId: 'truck-001', latitude: 45.7, longitude: 4.9, reportedAt: '2026-12-22T10:00:01Z' },
    ]);
  });
});
