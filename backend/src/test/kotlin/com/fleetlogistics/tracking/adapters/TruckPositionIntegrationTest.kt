package com.fleetlogistics.tracking.adapters

import com.fleetlogistics.TestcontainersConfiguration
import org.awaitility.kotlin.atMost
import org.awaitility.kotlin.await
import org.awaitility.kotlin.untilAsserted
import org.junit.jupiter.api.Test
import org.springframework.beans.factory.annotation.Autowired
import org.springframework.boot.test.context.SpringBootTest
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc
import org.springframework.context.annotation.Import
import org.springframework.jdbc.core.JdbcTemplate
import org.springframework.kafka.core.KafkaTemplate
import org.springframework.test.web.servlet.MockMvc
import org.springframework.test.web.servlet.get
import java.time.Duration
import kotlin.test.assertEquals

/** A message published on Kafka ends up stored in PostgreSQL and exposed by the REST API. */
@SpringBootTest
@AutoConfigureMockMvc
@Import(TestcontainersConfiguration::class)
class TruckPositionIntegrationTest {

    @Autowired
    lateinit var kafkaTemplate: KafkaTemplate<String, String>

    @Autowired
    lateinit var jdbcTemplate: JdbcTemplate

    @Autowired
    lateinit var mockMvc: MockMvc

    @Test
    fun `a reported position is stored, then updated, one row per truck`() {
        publish(
            id = "6f1c1f0e-1d6b-4c8e-9a43-1f0f3f6b2a01",
            time = "2026-12-22T10:00:00Z",
            latitude = 45.7578,
            longitude = 4.8320,
        )

        await atMost Duration.ofSeconds(30) untilAsserted {
            assertEquals(45.7578, latitudeOf("truck-it-1"))
        }

        publish(
            id = "6f1c1f0e-1d6b-4c8e-9a43-1f0f3f6b2a02",
            time = "2026-12-22T10:00:10Z",
            latitude = 48.8566,
            longitude = 2.3522,
        )

        await atMost Duration.ofSeconds(30) untilAsserted {
            assertEquals(48.8566, latitudeOf("truck-it-1"))
        }
        assertEquals(
            1,
            jdbcTemplate.queryForObject(
                "select count(*) from tracking.truck_position where truck_id = 'truck-it-1'",
                Int::class.java,
            ),
        )

        mockMvc.get("/api/tracking/positions").andExpect {
            status { isOk() }
            jsonPath("$[?(@.truckId == 'truck-it-1')].latitude") { value(48.8566) }
            jsonPath("$[?(@.truckId == 'truck-it-1')].longitude") { value(2.3522) }
        }
    }

    private fun publish(id: String, time: String, latitude: Double, longitude: Double) {
        val payload = """
            {"type":"TruckPositionReported","version":1,"id":"$id","simulatedTime":"$time",
             "data":{"truckId":"truck-it-1","latitude":$latitude,"longitude":$longitude}}
        """.trimIndent()
        kafkaTemplate.send(TrackingTopics.POSITIONS, "truck-it-1", payload).get()
    }

    private fun latitudeOf(truckId: String): Double? = jdbcTemplate.queryForList(
        "select latitude from tracking.truck_position where truck_id = ?",
        Double::class.java,
        truckId,
    )
        .firstOrNull()
}
