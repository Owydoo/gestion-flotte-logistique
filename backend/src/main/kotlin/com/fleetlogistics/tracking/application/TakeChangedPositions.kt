package com.fleetlogistics.tracking.application

import com.fleetlogistics.tracking.domain.TruckTracking

/**
 * Inbound port: take the trucks whose position changed since the previous call.
 *
 * Called about once per second by the real-time stream, which sends the result as one batch.
 */
fun interface TakeChangedPositions {
    fun take(): List<TruckTracking>
}
