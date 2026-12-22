package com.fleetlogistics.tracking.application

import com.fleetlogistics.tracking.domain.GeoPosition
import com.fleetlogistics.tracking.domain.TruckId
import com.fleetlogistics.tracking.domain.TruckTracking
import org.junit.jupiter.api.Test
import java.time.Instant
import kotlin.test.assertEquals

class ChangedPositionsTest {

    private val changedPositions = ChangedPositions()
    private val t0 = Instant.parse("2026-12-22T10:00:00Z")

    private fun tracking(truckId: String, latitude: Double, at: Instant) =
        TruckTracking(TruckId(truckId), GeoPosition(latitude, 4.8320), at)

    @Test
    fun `several positions of a truck within one batch give a single update, the latest`() {
        changedPositions.record(tracking("truck-1", 45.70, t0))
        changedPositions.record(tracking("truck-1", 45.71, t0.plusMillis(300)))
        changedPositions.record(tracking("truck-2", 46.00, t0.plusMillis(400)))
        changedPositions.record(tracking("truck-1", 45.72, t0.plusMillis(600)))

        assertEquals(
            listOf(tracking("truck-1", 45.72, t0.plusMillis(600)), tracking("truck-2", 46.00, t0.plusMillis(400))),
            changedPositions.take(),
        )
    }

    @Test
    fun `a batch only contains the trucks changed since the previous one`() {
        changedPositions.record(tracking("truck-1", 45.70, t0))
        changedPositions.record(tracking("truck-2", 46.00, t0))
        changedPositions.take()

        changedPositions.record(tracking("truck-2", 46.01, t0.plusSeconds(1)))

        assertEquals(listOf(tracking("truck-2", 46.01, t0.plusSeconds(1))), changedPositions.take())
        assertEquals(emptyList(), changedPositions.take())
    }

    @Test
    fun `an older position does not replace a newer one in the batch`() {
        changedPositions.record(tracking("truck-1", 45.72, t0.plusSeconds(1)))
        changedPositions.record(tracking("truck-1", 45.70, t0))

        assertEquals(listOf(tracking("truck-1", 45.72, t0.plusSeconds(1))), changedPositions.take())
    }
}
