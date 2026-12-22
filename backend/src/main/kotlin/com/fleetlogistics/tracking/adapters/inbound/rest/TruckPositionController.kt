package com.fleetlogistics.tracking.adapters.inbound.rest

import com.fleetlogistics.tracking.application.ListLatestPositions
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
    fun positions(): List<TruckPositionResponse> =
        listLatestPositions.listAll().map {
            TruckPositionResponse(
                truckId = it.truckId.value,
                latitude = it.position.latitude,
                longitude = it.position.longitude,
                reportedAt = it.reportedAt,
            )
        }
}

data class TruckPositionResponse(
    val truckId: String,
    val latitude: Double,
    val longitude: Double,
    val reportedAt: Instant,
)
