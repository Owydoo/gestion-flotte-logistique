package com.fleetlogistics.tracking.adapters.inbound.kafka

import com.fleetlogistics.tracking.adapters.TrackingTopics
import com.fleetlogistics.tracking.application.ReportTruckPosition
import com.fleetlogistics.tracking.application.ReportTruckPositionCommand
import org.slf4j.LoggerFactory
import org.springframework.kafka.annotation.KafkaListener
import org.springframework.stereotype.Component
import tools.jackson.databind.json.JsonMapper
import tools.jackson.module.kotlin.readValue

@Component
class TruckPositionConsumer(
    private val reportTruckPosition: ReportTruckPosition,
    private val jsonMapper: JsonMapper,
) {
    private val log = LoggerFactory.getLogger(javaClass)

    @KafkaListener(topics = [TrackingTopics.POSITIONS], groupId = "backend-tracking")
    fun onMessage(payload: String) {
        val message = jsonMapper.readValue<TruckPositionReportedMessage>(payload)
        if (message.type != TruckPositionReportedMessage.TYPE || message.version != TruckPositionReportedMessage.VERSION) {
            log.warn("Ignoring message {} of type {} v{}", message.id, message.type, message.version)
            return
        }
        log.debug("Position of truck {} received", message.data.truckId)
        reportTruckPosition.report(
            ReportTruckPositionCommand(
                truckId = message.data.truckId,
                latitude = message.data.latitude,
                longitude = message.data.longitude,
                reportedAt = message.simulatedTime,
            ),
        )
    }
}
