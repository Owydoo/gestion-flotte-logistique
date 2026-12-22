package com.fleetlogistics.tracking.application

import com.fleetlogistics.tracking.domain.TruckId
import com.fleetlogistics.tracking.domain.TruckTracking

/**
 * Positions changed since they were last taken, at most one per truck.
 *
 * Several positions of the same truck recorded between two calls to [take] are merged:
 * only the most recent one is kept. Thread-safe: positions are recorded by the Kafka
 * consumers and taken by the stream scheduler.
 */
class ChangedPositions : TakeChangedPositions {
    private val lock = Any()
    private var pending = LinkedHashMap<TruckId, TruckTracking>()

    fun record(tracking: TruckTracking) {
        synchronized(lock) {
            val current = pending[tracking.truckId]
            if (current == null || !tracking.reportedAt.isBefore(current.reportedAt)) {
                pending[tracking.truckId] = tracking
            }
        }
    }

    override fun take(): List<TruckTracking> =
        synchronized(lock) {
            val batch = pending.values.toList()
            pending = LinkedHashMap()
            batch
        }
}
