package com.fleetlogistics.tracking.application

import com.fleetlogistics.tracking.domain.TruckTracking

/** Inbound port: read the last known position of every truck. */
fun interface ListLatestPositions {
    fun listAll(): List<TruckTracking>
}
