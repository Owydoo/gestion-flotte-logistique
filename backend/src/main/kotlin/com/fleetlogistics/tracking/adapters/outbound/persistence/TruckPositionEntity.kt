package com.fleetlogistics.tracking.adapters.outbound.persistence

import jakarta.persistence.Column
import jakarta.persistence.Entity
import jakarta.persistence.Id
import jakarta.persistence.Table
import java.time.Instant

/** JPA entity, distinct from the domain model: one row per truck. */
@Entity
@Table(name = "truck_position", schema = "tracking")
class TruckPositionEntity(
    @Id
    @Column(name = "truck_id")
    var truckId: String,
    @Column(nullable = false)
    var latitude: Double,
    @Column(nullable = false)
    var longitude: Double,
    @Column(name = "reported_at", nullable = false)
    var reportedAt: Instant,
)
