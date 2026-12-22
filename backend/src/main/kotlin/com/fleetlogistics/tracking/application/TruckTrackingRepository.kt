package com.fleetlogistics.tracking.application

import com.fleetlogistics.tracking.domain.TruckId
import com.fleetlogistics.tracking.domain.TruckTracking

/** Outbound port: storage of the last position of each truck. */
interface TruckTrackingRepository {
    fun findById(truckId: TruckId): TruckTracking?
    fun save(tracking: TruckTracking)
    fun findAll(): List<TruckTracking>
}
