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
    private val changedPositions = ChangedPositions()
    private val service = TrackingService(repository, changedPositions)
    private val t0 = Instant.parse("2026-12-22T10:00:00Z")
    private val lyon = TruckTracking(TruckId("truck-1"), GeoPosition(45.7578, 4.8320), t0)

    @Test
    fun `the first position of a truck is saved and marked as changed`() {
        every { repository.findById(TruckId("truck-1")) } returns null
        val saved = slot<TruckTracking>()
        every { repository.save(capture(saved)) } returns Unit

        service.report(ReportTruckPositionCommand("truck-1", 45.7578, 4.8320, t0))

        assertEquals(lyon, saved.captured)
        assertEquals(listOf(lyon), changedPositions.take())
    }

    @Test
    fun `a new position updates the existing tracking and is marked as changed`() {
        every { repository.findById(TruckId("truck-1")) } returns lyon
        val paris = TruckTracking(TruckId("truck-1"), GeoPosition(48.8566, 2.3522), t0.plusSeconds(10))

        service.report(ReportTruckPositionCommand("truck-1", 48.8566, 2.3522, t0.plusSeconds(10)))

        verify { repository.save(paris) }
        assertEquals(listOf(paris), changedPositions.take())
    }

    @Test
    fun `the same position reported again is saved but not marked as changed`() {
        every { repository.findById(TruckId("truck-1")) } returns lyon

        service.report(ReportTruckPositionCommand("truck-1", 45.7578, 4.8320, t0.plusSeconds(10)))

        verify { repository.save(lyon.copy(reportedAt = t0.plusSeconds(10))) }
        assertEquals(emptyList(), changedPositions.take())
    }

    @Test
    fun `an older position is neither saved nor marked as changed`() {
        every { repository.findById(TruckId("truck-1")) } returns lyon

        service.report(ReportTruckPositionCommand("truck-1", 48.8566, 2.3522, t0.minusSeconds(10)))

        verify(exactly = 0) { repository.save(any()) }
        assertEquals(emptyList(), changedPositions.take())
    }
}
