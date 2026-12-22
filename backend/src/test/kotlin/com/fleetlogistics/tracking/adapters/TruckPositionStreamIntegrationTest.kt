package com.fleetlogistics.tracking.adapters

import com.fleetlogistics.TestcontainersConfiguration
import org.awaitility.kotlin.atMost
import org.awaitility.kotlin.await
import org.awaitility.kotlin.untilAsserted
import org.junit.jupiter.api.Test
import org.springframework.beans.factory.annotation.Autowired
import org.springframework.boot.test.context.SpringBootTest
import org.springframework.boot.test.web.server.LocalServerPort
import org.springframework.context.annotation.Import
import org.springframework.kafka.core.KafkaTemplate
import java.net.URI
import java.net.http.HttpClient
import java.net.http.HttpRequest
import java.net.http.HttpResponse
import java.time.Duration
import java.util.concurrent.CopyOnWriteArrayList
import kotlin.test.assertEquals
import kotlin.test.assertTrue

/** Positions published on Kafka reach the SSE stream, batched: one update per truck and per tick. */
@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
@Import(TestcontainersConfiguration::class)
class TruckPositionStreamIntegrationTest {

    @Autowired
    lateinit var kafkaTemplate: KafkaTemplate<String, String>

    @LocalServerPort
    var port: Int = 0

    @Test
    fun `the stream sends the latest position of a moving truck`() {
        val lines = CopyOnWriteArrayList<String>()
        val client = HttpClient.newHttpClient()
        val request = HttpRequest.newBuilder(URI.create("http://localhost:$port/api/tracking/positions/stream"))
            .header("Accept", "text/event-stream")
            .build()
        val response = client.sendAsync(request, HttpResponse.BodyHandlers.ofLines())
            .thenApply { response ->
                assertEquals(
                    "text/event-stream",
                    response.headers().firstValue("Content-Type").orElse("").substringBefore(';'),
                )
                Thread.ofVirtual().start { response.body().forEach(lines::add) }
            }

        try {
            await atMost Duration.ofSeconds(10) untilAsserted { assertTrue(lines.any { it.startsWith(":connected") }) }

            // Three positions in a row, sent faster than one tick.
            publish("2026-12-22T10:00:00.000Z", 45.7000)
            publish("2026-12-22T10:00:00.300Z", 45.7100)
            publish("2026-12-22T10:00:00.600Z", 45.7200)

            await atMost Duration.ofSeconds(30) untilAsserted {
                assertTrue(lines.any { it.startsWith("data:") && it.contains("\"latitude\":45.72") }, "lines: $lines")
            }
            // Every update of the stream carries at most one position for this truck.
            lines.filter { it.startsWith("data:") }.forEach { assertTrue(it.split("truck-sse-1").size <= 2, it) }
            assertTrue(lines.contains("event:positions"), "lines: $lines")
        } finally {
            response.cancel(true)
            client.shutdownNow()
        }
    }

    private fun publish(time: String, latitude: Double) {
        val payload = """
            {"type":"TruckPositionReported","version":1,"id":"${java.util.UUID.randomUUID()}","simulatedTime":"$time",
             "data":{"truckId":"truck-sse-1","latitude":$latitude,"longitude":4.832}}
        """.trimIndent()
        kafkaTemplate.send(TrackingTopics.POSITIONS, "truck-sse-1", payload).get()
    }
}
