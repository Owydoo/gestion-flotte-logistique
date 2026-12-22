package com.fleetlogistics.tracking.adapters

import com.fleetlogistics.tracking.application.ChangedPositions
import com.fleetlogistics.tracking.application.TrackingService
import com.fleetlogistics.tracking.application.TruckTrackingRepository
import org.apache.kafka.clients.admin.NewTopic
import org.springframework.context.annotation.Bean
import org.springframework.context.annotation.Configuration
import org.springframework.kafka.config.TopicBuilder
import org.springframework.scheduling.annotation.EnableScheduling

/** Wires the framework-free application layer of the Tracking module into Spring. */
@Configuration(proxyBeanMethods = false)
@EnableScheduling // Sends the batched position stream (see adapters.inbound.sse).
class TrackingConfiguration {

    @Bean
    fun changedPositions(): ChangedPositions = ChangedPositions()

    @Bean
    fun trackingService(repository: TruckTrackingRepository, changedPositions: ChangedPositions): TrackingService =
        TrackingService(repository, changedPositions)

    @Bean
    fun positionsTopic(): NewTopic = TopicBuilder.name(TrackingTopics.POSITIONS).partitions(3).build()
}

object TrackingTopics {
    const val POSITIONS = "tracking.positions"
}
