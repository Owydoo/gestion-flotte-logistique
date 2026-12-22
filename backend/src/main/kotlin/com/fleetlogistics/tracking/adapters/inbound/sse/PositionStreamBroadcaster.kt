package com.fleetlogistics.tracking.adapters.inbound.sse

import com.fleetlogistics.tracking.adapters.inbound.rest.TruckPositionResponse
import com.fleetlogistics.tracking.application.TakeChangedPositions
import org.slf4j.LoggerFactory
import org.springframework.context.event.ContextClosedEvent
import org.springframework.context.event.EventListener
import org.springframework.http.MediaType
import org.springframework.scheduling.annotation.Scheduled
import org.springframework.stereotype.Component
import org.springframework.web.servlet.mvc.method.annotation.SseEmitter
import java.time.Duration
import java.util.concurrent.CopyOnWriteArrayList

/**
 * Keeps the open SSE connections and sends them, at a fixed rate, the positions changed since the previous send.
 *
 * One batch is taken per tick and sent to every subscriber. When nothing changed for a while,
 * a comment is sent instead, so that proxies keep the connection open and dead clients are detected.
 */
@Component
class PositionStreamBroadcaster(
    private val takeChangedPositions: TakeChangedPositions,
) {
    private val log = LoggerFactory.getLogger(javaClass)
    private val emitters = CopyOnWriteArrayList<SseEmitter>()
    private var idleTicks = 0 // Only touched by the scheduler thread.

    fun subscribe(): SseEmitter {
        // The browser reconnects by itself when the stream ends: a timeout only renews the connection.
        val emitter = SseEmitter(CONNECTION_TIMEOUT.toMillis())
        emitter.onCompletion { emitters.remove(emitter) }
        emitter.onTimeout { emitter.complete() }
        emitter.onError { emitters.remove(emitter) }
        // Sent right away, so that the headers are flushed and the browser knows the stream is open.
        emitter.send(SseEmitter.event().reconnectTime(RECONNECT_DELAY.toMillis()).comment("connected"))
        emitters.add(emitter)
        log.debug("SSE client subscribed ({} open)", emitters.size)
        return emitter
    }

    @Scheduled(fixedRateString = "\${fleet.tracking.stream.interval-ms:1000}")
    fun publishChangedPositions() {
        val changed = takeChangedPositions.take()
        if (changed.isEmpty()) {
            if (++idleTicks >= HEARTBEAT_TICKS) {
                idleTicks = 0
                sendToAll { it.comment("keep-alive") }
            }
            return
        }
        idleTicks = 0
        val payload = changed.map(TruckPositionResponse::from)
        sendToAll { it.name(POSITIONS_EVENT).data(payload, MediaType.APPLICATION_JSON) }
    }

    @EventListener(ContextClosedEvent::class)
    fun closeAll() {
        // Lets the server shut down without waiting for the open streams.
        emitters.forEach { it.complete() }
        emitters.clear()
    }

    private fun sendToAll(event: (SseEmitter.SseEventBuilder) -> SseEmitter.SseEventBuilder) {
        for (emitter in emitters) {
            try {
                emitter.send(event(SseEmitter.event()))
            } catch (e: Exception) {
                // The client is gone: the servlet container completes the request by itself.
                log.debug("Dropping SSE client: {}", e.message)
                emitters.remove(emitter)
            }
        }
    }

    companion object {
        const val POSITIONS_EVENT = "positions"
        private val CONNECTION_TIMEOUT: Duration = Duration.ofMinutes(30)
        private val RECONNECT_DELAY: Duration = Duration.ofSeconds(2)
        private const val HEARTBEAT_TICKS = 15
    }
}
