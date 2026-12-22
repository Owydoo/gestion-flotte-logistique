package com.fleetlogistics.tracking.adapters.outbound.persistence

import com.fleetlogistics.tracking.application.TruckTrackingRepository
import com.fleetlogistics.tracking.domain.GeoPosition
import com.fleetlogistics.tracking.domain.TruckId
import com.fleetlogistics.tracking.domain.TruckTracking
import org.springframework.data.repository.findByIdOrNull
import org.springframework.stereotype.Repository

@Repository
class JpaTruckTrackingRepository(
    private val jpaRepository: TruckPositionJpaRepository,
) : TruckTrackingRepository {

    override fun findById(truckId: TruckId): TruckTracking? =
        jpaRepository.findByIdOrNull(truckId.value)?.toDomain()

    override fun save(tracking: TruckTracking) {
        jpaRepository.save(tracking.toEntity())
    }

    override fun findAll(): List<TruckTracking> = jpaRepository.findAll().map { it.toDomain() }

    private fun TruckPositionEntity.toDomain() =
        TruckTracking(TruckId(truckId), GeoPosition(latitude, longitude), reportedAt)

    private fun TruckTracking.toEntity() =
        TruckPositionEntity(truckId.value, position.latitude, position.longitude, reportedAt)
}
