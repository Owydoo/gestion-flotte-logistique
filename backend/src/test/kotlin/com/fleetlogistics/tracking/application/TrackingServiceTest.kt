package com.fleetlogistics.tracking.application

import com.fleetlogistics.tracking.domain.GeoPosition
import com.fleetlogistics.tracking.domain.TruckId
import com.fleetlogistics.tracking.domain.TruckTracking
import io.mockk.every
import io.mockk.mockk
import io.mockk.slot
import io.mockk.verify
import org.junit.jupiter.api.Test
import java.time.Instant
import kotlin.test.assertEquals

class TrackingServiceTest {

    private val repository = mockk<TruckTrackingRepository>(relaxed = true)
    private val service = TrackingService(repository)
    private val t0 = Instant.parse("2026-12-22T10:00:00Z")

    @Test
    fun `the first position of a truck is saved`() {
        every { repository.findById(TruckId("truck-1")) } returns null
        val saved = slot<TruckTracking>()
        every { repository.save(capture(saved)) } returns Unit

        service.report(ReportTruckPositionCommand("truck-1", 45.7578, 4.8320, t0))

        assertEquals(TruckTracking(TruckId("truck-1"), GeoPosition(45.7578, 4.8320), t0), saved.captured)
    }

    @Test
    fun `a new position updates the existing tracking`() {
        every { repository.findById(TruckId("truck-1")) } returns
            TruckTracking(TruckId("truck-1"), GeoPosition(45.7578, 4.8320), t0)

        service.report(ReportTruckPositionCommand("truck-1", 48.8566, 2.3522, t0.plusSeconds(10)))

        verify {
            repository.save(TruckTracking(TruckId("truck-1"), GeoPosition(48.8566, 2.3522), t0.plusSeconds(10)))
        }
    }
}
