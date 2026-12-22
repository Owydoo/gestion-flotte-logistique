package com.fleetlogistics.tracking.adapters.inbound.sse

import org.springframework.http.MediaType
import org.springframework.web.bind.annotation.GetMapping
import org.springframework.web.bind.annotation.RequestMapping
import org.springframework.web.bind.annotation.RestController
import org.springframework.web.servlet.mvc.method.annotation.SseEmitter

/**
 * Real-time stream of the truck positions (Server-Sent Events).
 *
 * About once per second, a `positions` event carries the trucks whose position changed
 * since the previous event, as a JSON array (same items as `GET /api/tracking/positions`).
 */
@RestController
@RequestMapping("/api/tracking")
class TruckPositionStreamController(
    private val broadcaster: PositionStreamBroadcaster,
) {
    @GetMapping("/positions/stream", produces = [MediaType.TEXT_EVENT_STREAM_VALUE])
    fun stream(): SseEmitter = broadcaster.subscribe()
}
