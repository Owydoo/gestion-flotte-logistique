package com.fleetlogistics.tracking.adapters.inbound.rest

import com.fleetlogistics.tracking.application.ListLatestPositions
import com.fleetlogistics.tracking.domain.TruckTracking
import org.springframework.web.bind.annotation.GetMapping
import org.springframework.web.bind.annotation.RequestMapping
import org.springframework.web.bind.annotation.RestController
import java.time.Instant

@RestController
@RequestMapping("/api/tracking")
class TruckPositionController(
    private val listLatestPositions: ListLatestPositions,
) {
    @GetMapping("/positions")
    fun positions(): List<TruckPositionResponse> = listLatestPositions.listAll().map(TruckPositionResponse::from)
}

/** Position of a truck as seen by the web application, in the REST API and in the SSE stream. */
data class TruckPositionResponse(
    val truckId: String,
    val latitude: Double,
    val longitude: Double,
    val reportedAt: Instant,
) {
    companion object {
        fun from(tracking: TruckTracking) = TruckPositionResponse(
            truckId = tracking.truckId.value,
            latitude = tracking.position.latitude,
            longitude = tracking.position.longitude,
            reportedAt = tracking.reportedAt,
        )
    }
}
