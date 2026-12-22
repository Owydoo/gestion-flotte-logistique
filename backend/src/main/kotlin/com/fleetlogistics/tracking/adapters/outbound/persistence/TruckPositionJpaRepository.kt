package com.fleetlogistics.tracking.adapters.outbound.persistence

import org.springframework.data.jpa.repository.JpaRepository

interface TruckPositionJpaRepository : JpaRepository<TruckPositionEntity, String>
