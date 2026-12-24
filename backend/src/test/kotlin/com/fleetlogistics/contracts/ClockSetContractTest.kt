package com.fleetlogistics.contracts

import com.networknt.schema.InputFormat
import com.networknt.schema.Schema
import com.networknt.schema.SchemaLocation
import com.networknt.schema.SchemaRegistry
import com.networknt.schema.SpecificationVersion
import org.junit.jupiter.api.Test
import tools.jackson.databind.json.JsonMapper
import tools.jackson.module.kotlin.kotlinModule
import tools.jackson.module.kotlin.readValue
import java.io.File
import java.math.BigDecimal
import java.time.OffsetDateTime
import java.util.UUID
import kotlin.test.assertEquals
import kotlin.test.assertTrue

/**
 * Contract test of ClockSet (HorlogeRéglée): the generated class conforms to contracts/schemas, and reads the
 * messages the simulator publishes. No module of the back-end reads the clock topic yet.
 */
class ClockSetContractTest {

    private val jsonMapper = JsonMapper.builder().addModule(kotlinModule()).build()

    private val message = ClockSetV1(
        type = "ClockSet",
        version = 1,
        id = UUID.fromString("0b6b9a4e-58f4-4c55-9a52-7c0d1f6f6c11"),
        simulatedTime = OffsetDateTime.parse("2026-12-23T18:00:00Z"),
        data = ClockSetV1.Data(
            referenceSimulatedTime = OffsetDateTime.parse("2026-12-23T18:00:00Z"),
            referenceRealTime = OffsetDateTime.parse("2026-12-23T09:00:00Z"),
            speed = BigDecimal("10.0"),
        ),
    )

    /** As the simulator serializes it (simulator/tests/test_messages.py). */
    private val simulatorPayload = """{"type":"ClockSet","version":1,"id":"0b6b9a4e-58f4-4c55-9a52-7c0d1f6f6c11",
        "simulatedTime":"2026-12-23T18:00:00Z","data":{"referenceSimulatedTime":"2026-12-23T18:00:00Z",
        "referenceRealTime":"2026-12-23T09:00:00Z","speed":10.0}}"""

    @Test
    fun `a serialized message conforms to the envelope and to the ClockSet schema`() {
        val payload = jsonMapper.writeValueAsString(message)

        assertEquals(emptyList(), errors(ENVELOPE, payload))
        assertEquals(emptyList(), errors(CLOCK_SET, payload))
    }

    @Test
    fun `a message of the simulator conforms to the schema and is read into the generated class`() {
        assertEquals(emptyList(), errors(CLOCK_SET, simulatorPayload))
        assertEquals(message, jsonMapper.readValue<ClockSetV1>(simulatorPayload))
    }

    @Test
    fun `a paused clock conforms to the schema`() {
        assertEquals(emptyList(), errors(CLOCK_SET, simulatorPayload.replace("\"speed\":10.0", "\"speed\":0")))
    }

    @Test
    fun `the schema rejects a negative speed`() {
        assertTrue(errors(CLOCK_SET, simulatorPayload.replace("\"speed\":10.0", "\"speed\":-1")).isNotEmpty())
    }

    @Test
    fun `the schema rejects a message without a required field`() {
        val payload = simulatorPayload.replace("\"referenceRealTime\":\"2026-12-23T09:00:00Z\",", "")

        assertTrue(errors(CLOCK_SET, payload).isNotEmpty())
    }

    @Test
    fun `the schema rejects a reference time that is not a date-time`() {
        val payload = simulatorPayload.replace(
            "\"referenceRealTime\":\"2026-12-23T09:00:00Z\"",
            "\"referenceRealTime\":\"yesterday\"",
        )

        assertTrue(errors(CLOCK_SET, payload).isNotEmpty())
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
        val CLOCK_SET: Schema = registry.getSchema(SchemaLocation.of("${CONTRACTS_ID}clock-set.v1.schema.json"))
    }
}
