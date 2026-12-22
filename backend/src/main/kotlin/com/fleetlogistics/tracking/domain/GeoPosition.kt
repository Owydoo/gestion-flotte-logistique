package com.fleetlogistics.tracking.domain

/** A point on Earth, in decimal degrees (WGS 84). */
data class GeoPosition(val latitude: Double, val longitude: Double) {
    init {
        require(latitude in -90.0..90.0) { "Latitude must be between -90 and 90, got $latitude" }
        require(longitude in -180.0..180.0) { "Longitude must be between -180 and 180, got $longitude" }
    }
}
