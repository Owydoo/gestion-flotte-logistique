package com.fleetlogistics.tracking.adapters.inbound.kafka

import com.fleetlogistics.contracts.TruckPositionReportedV1
import com.fleetlogistics.tracking.application.ReportTruckPositionCommand
import com.networknt.schema.InputFormat
import com.networknt.schema.Schema
import com.networknt.schema.SchemaLocation
import com.networknt.schema.SchemaRegistry
import com.networknt.schema.SpecificationVersion
import org.junit.jupiter.api.Test
import tools.jackson.databind.json.JsonMapper
import tools.jackson.module.kotlin.kotlinModule
import java.io.File
import java.math.BigDecimal
import java.time.Instant
import java.time.OffsetDateTime
import java.util.UUID
import kotlin.test.assertEquals
import kotlin.test.assertTrue

/** Contract test: messages of the generated classes conform to contracts/schemas, and the consumer accepts them. */
class TruckPositionContractTest {

    private val jsonMapper = JsonMapper.builder().addModule(kotlinModule()).build()

    private val message = TruckPositionReportedV1(
        type = "TruckPositionReported",
        version = 1,
        id = UUID.fromString("6f1c1f0e-1d6b-4c8e-9a43-1f0f3f6b2a01"),
        simulatedTime = OffsetDateTime.parse("2026-12-22T10:00:00Z"),
        data = TruckPositionReportedV1.Data(
            truckId = "truck-001",
            latitude = BigDecimal("45.7578"),
            longitude = BigDecimal("4.832"),
        ),
    )

    @Test
    fun `a serialized message conforms to the envelope and to the TruckPositionReported schema`() {
        val payload = jsonMapper.writeValueAsString(message)

        assertEquals(emptyList(), errors(ENVELOPE, payload))
        assertEquals(emptyList(), errors(TRUCK_POSITION_REPORTED, payload))
    }

    @Test
    fun `the consumer accepts a message that conforms to the contract`() {
        val payload = jsonMapper.writeValueAsString(message)
        val commands = mutableListOf<ReportTruckPositionCommand>()

        TruckPositionConsumer({ commands += it }, jsonMapper).onMessage(payload)

        assertEquals(
            listOf(ReportTruckPositionCommand("truck-001", 45.7578, 4.832, Instant.parse("2026-12-22T10:00:00Z"))),
            commands,
        )
    }

    @Test
    fun `the schema rejects a message without a required field`() {
        val payload = """{"type":"TruckPositionReported","version":1,"simulatedTime":"2026-12-22T10:00:00Z",
            "data":{"truckId":"truck-001","latitude":45.7578,"longitude":4.832}}"""

        assertTrue(errors(TRUCK_POSITION_REPORTED, payload).isNotEmpty())
    }

    private fun errors(schema: Schema, payload: String): List<String> =
        schema.validate(payload, InputFormat.JSON) { context ->
            context.executionConfig { it.formatAssertionsEnabled(true) }
        }.map { it.toString() }

    private companion object {
        const val CONTRACTS_ID = "https://fleetlogistics.example/contracts/"

        // Schemas are read from contracts/schemas (path given by the Gradle test task), resolved through their $id.
        val schemaFiles: Map<String, String> =
            File(System.getProperty("contracts.schemas.dir")).listFiles { file -> file.name.endsWith(".schema.json") }!!
                .associate { file -> CONTRACTS_ID + file.name to file.readText() }
        val registry: SchemaRegistry =
            SchemaRegistry.withDefaultDialect(SpecificationVersion.DRAFT_7) { it.schemas(schemaFiles) }
        val ENVELOPE: Schema = registry.getSchema(SchemaLocation.of("${CONTRACTS_ID}envelope.v1.schema.json"))
        val TRUCK_POSITION_REPORTED: Schema =
            registry.getSchema(SchemaLocation.of("${CONTRACTS_ID}truck-position-reported.v1.schema.json"))
    }
}
