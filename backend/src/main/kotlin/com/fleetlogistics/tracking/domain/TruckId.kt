package com.fleetlogistics.tracking.domain

/** Identifier of a truck, as known by the whole system. */
@JvmInline
value class TruckId(val value: String) {
    init {
        require(value.isNotBlank()) { "Truck id must not be blank" }
    }

    override fun toString(): String = value
}
