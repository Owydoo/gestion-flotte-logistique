import { Component, OnInit, inject } from '@angular/core';
import { FleetMap } from './map/fleet-map';
import { TruckPositionsService } from './tracking/truck-positions.service';

@Component({
  imports: [FleetMap],
  selector: 'app-root',
  styleUrl: './app.css',
  templateUrl: './app.html',
})
export class App implements OnInit {
  protected readonly trucks = inject(TruckPositionsService);

  ngOnInit(): void {
    this.trucks.start();
  }
}
