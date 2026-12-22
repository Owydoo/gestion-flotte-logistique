package com.fleetlogistics.tracking.adapters.inbound.kafka

import com.fleetlogistics.contracts.TruckPositionReportedV1
import com.fleetlogistics.tracking.adapters.TrackingTopics
import com.fleetlogistics.tracking.application.ReportTruckPosition
import com.fleetlogistics.tracking.application.ReportTruckPositionCommand
import org.slf4j.LoggerFactory
import org.springframework.kafka.annotation.KafkaListener
import org.springframework.stereotype.Component
import tools.jackson.databind.JsonNode
import tools.jackson.databind.json.JsonMapper
import tools.jackson.module.kotlin.readValue

/** Reads `TruckPositionReported` messages, deserialized into the class generated from `contracts/schemas`. */
@Component
class TruckPositionConsumer(
    private val reportTruckPosition: ReportTruckPosition,
    private val jsonMapper: JsonMapper,
) {
    private val log = LoggerFactory.getLogger(javaClass)

    @KafkaListener(topics = [TrackingTopics.POSITIONS], groupId = "backend-tracking")
    fun onMessage(payload: String) {
        // Check the envelope first: the generated class rejects any other type or version.
        val envelope = jsonMapper.readTree(payload)
        val type = envelope.textOf("type")
        val version = envelope.path("version").asInt()
        if (type != TYPE || version != VERSION) {
            log.warn("Ignoring message {} of type {} v{}", envelope.textOf("id"), type, version)
            return
        }
        val message = jsonMapper.readValue<TruckPositionReportedV1>(payload)
        log.debug("Position of truck {} received", message.data.truckId)
        reportTruckPosition.report(
            ReportTruckPositionCommand(
                truckId = message.data.truckId,
                latitude = message.data.latitude.toDouble(),
                longitude = message.data.longitude.toDouble(),
                reportedAt = message.simulatedTime.toInstant(),
            ),
        )
    }

    private fun JsonNode.textOf(field: String): String? = path(field).takeIf { it.isString }?.asString()

    private companion object {
        const val TYPE = "TruckPositionReported"
        const val VERSION = 1
    }
}
