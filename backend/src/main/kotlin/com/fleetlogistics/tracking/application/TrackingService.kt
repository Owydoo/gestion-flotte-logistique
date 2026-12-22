package com.fleetlogistics.tracking.application

import com.fleetlogistics.tracking.domain.GeoPosition
import com.fleetlogistics.tracking.domain.TruckId
import com.fleetlogistics.tracking.domain.TruckTracking

/** Use cases of the Tracking module. Framework-free: wired by the adapters. */
class TrackingService(
    private val repository: TruckTrackingRepository,
) : ReportTruckPosition, ListLatestPositions {

    override fun report(command: ReportTruckPositionCommand) {
        val truckId = TruckId(command.truckId)
        val position = GeoPosition(command.latitude, command.longitude)
        val updated = repository.findById(truckId)
            ?.reportPosition(position, command.reportedAt)
            ?: TruckTracking.firstPosition(truckId, position, command.reportedAt)
        repository.save(updated)
    }

    override fun listAll(): List<TruckTracking> = repository.findAll()
}
