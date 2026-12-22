package com.fleetlogistics.tracking.domain

import org.junit.jupiter.api.Test
import org.junit.jupiter.api.assertThrows
import java.time.Instant
import kotlin.test.assertEquals
import kotlin.test.assertSame

class TruckTrackingTest {

    private val lyon = GeoPosition(45.7578, 4.8320)
    private val paris = GeoPosition(48.8566, 2.3522)
    private val t0 = Instant.parse("2026-12-22T10:00:00Z")

    @Test
    fun `a newer position replaces the last known one`() {
        val tracking = TruckTracking.firstPosition(TruckId("truck-1"), lyon, t0)

        val updated = tracking.reportPosition(paris, t0.plusSeconds(10))

        assertEquals(paris, updated.position)
        assertEquals(t0.plusSeconds(10), updated.reportedAt)
    }

    @Test
    fun `an older position is ignored`() {
        val tracking = TruckTracking.firstPosition(TruckId("truck-1"), lyon, t0)

        val updated = tracking.reportPosition(paris, t0.minusSeconds(10))

        assertSame(tracking, updated)
    }

    @Test
    fun `latitude and longitude must be valid`() {
        assertThrows<IllegalArgumentException> { GeoPosition(91.0, 0.0) }
        assertThrows<IllegalArgumentException> { GeoPosition(0.0, -181.0) }
    }

    @Test
    fun `truck id must not be blank`() {
        assertThrows<IllegalArgumentException> { TruckId(" ") }
    }
}
