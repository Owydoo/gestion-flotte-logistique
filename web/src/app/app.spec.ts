import { Component, input } from '@angular/core';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { App } from './app';
import { FleetMap } from './map/fleet-map';
import { TruckPosition } from './tracking/truck-position';

/** Replaces the real map: WebGL is not available in the test environment. */
@Component({ selector: 'app-fleet-map', template: '' })
class FleetMapStub {
  readonly positions = input<readonly TruckPosition[]>([]);
}

describe('App', () => {
  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [App],
      providers: [provideHttpClient(), provideHttpClientTesting()],
    })
      .overrideComponent(App, { remove: { imports: [FleetMap] }, add: { imports: [FleetMapStub] } })
      .compileComponents();
  });

  it('loads the truck positions at startup and passes them to the map', async () => {
    const fixture = TestBed.createComponent(App);
    fixture.detectChanges();

    TestBed.inject(HttpTestingController)
      .expectOne('/api/tracking/positions')
      .flush([{ truckId: 'truck-001', latitude: 45.7578, longitude: 4.832, reportedAt: '2026-12-22T10:00:00Z' }]);
    await fixture.whenStable();

    const compiled = fixture.nativeElement as HTMLElement;
    expect(compiled.querySelector('.count')?.textContent).toContain('1 camion');
    const map = fixture.debugElement.children.find((el) => el.componentInstance instanceof FleetMapStub);
    expect(map?.componentInstance.positions()).toHaveLength(1);
  });
});
