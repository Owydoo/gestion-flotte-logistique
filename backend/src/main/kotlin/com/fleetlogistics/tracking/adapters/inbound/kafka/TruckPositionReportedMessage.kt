package com.fleetlogistics.tracking.adapters.inbound.kafka

import java.time.Instant
import java.util.UUID

/**
 * Kafka message `TruckPositionReported`, written by hand from
 * `contracts/schemas/truck-position-reported.v1.schema.json` (code generation comes later).
 */
data class TruckPositionReportedMessage(
    val type: String,
    val version: Int,
    val id: UUID,
    val simulatedTime: Instant,
    val data: Data,
) {
    data class Data(
        val truckId: String,
        val latitude: Double,
        val longitude: Double,
    )

    companion object {
        const val TYPE = "TruckPositionReported"
        const val VERSION = 1
    }
}
