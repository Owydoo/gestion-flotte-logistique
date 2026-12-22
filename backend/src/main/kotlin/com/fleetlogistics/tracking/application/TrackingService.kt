package com.fleetlogistics.tracking.application

import com.fleetlogistics.tracking.domain.GeoPosition
import com.fleetlogistics.tracking.domain.TruckId
import com.fleetlogistics.tracking.domain.TruckTracking

/** Use cases of the Tracking module. Framework-free: wired by the adapters. */
class TrackingService(
    private val repository: TruckTrackingRepository,
    private val changedPositions: ChangedPositions,
) : ReportTruckPosition,
    ListLatestPositions {

    override fun report(command: ReportTruckPositionCommand) {
        val truckId = TruckId(command.truckId)
        val position = GeoPosition(command.latitude, command.longitude)
        val existing = repository.findById(truckId)
        val updated = existing?.reportPosition(position, command.reportedAt)
            ?: TruckTracking.firstPosition(truckId, position, command.reportedAt)
        if (updated == existing) return // Late or replayed message: nothing changes.

        repository.save(updated)
        // A parked truck reports the same position again: the map has nothing to redraw.
        if (existing == null || updated.position != existing.position) {
            changedPositions.record(updated)
        }
    }

    override fun listAll(): List<TruckTracking> = repository.findAll()
}
