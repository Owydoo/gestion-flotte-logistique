package com.fleetlogistics.tracking.domain

import java.time.Instant

/**
 * Aggregate "Suivi de camion": the last known position of a truck.
 *
 * Only the most recent position is kept. A position reported earlier than the
 * current one (late or replayed message) is ignored.
 */
data class TruckTracking(
    val truckId: TruckId,
    val position: GeoPosition,
    val reportedAt: Instant,
) {
    fun reportPosition(newPosition: GeoPosition, at: Instant): TruckTracking =
        if (at.isBefore(reportedAt)) this else copy(position = newPosition, reportedAt = at)

    companion object {
        fun firstPosition(truckId: TruckId, position: GeoPosition, at: Instant): TruckTracking =
            TruckTracking(truckId, position, at)
    }
}
