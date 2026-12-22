package com.fleetlogistics.tracking.application

import java.time.Instant

/** Inbound port: a truck reports its position. */
fun interface ReportTruckPosition {
    fun report(command: ReportTruckPositionCommand)
}

data class ReportTruckPositionCommand(
    val truckId: String,
    val latitude: Double,
    val longitude: Double,
    val reportedAt: Instant,
)
