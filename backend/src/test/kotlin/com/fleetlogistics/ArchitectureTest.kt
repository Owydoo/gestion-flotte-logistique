package com.fleetlogistics

import com.tngtech.archunit.core.importer.ImportOption
import com.tngtech.archunit.junit.AnalyzeClasses
import com.tngtech.archunit.junit.ArchTest
import com.tngtech.archunit.lang.ArchRule
import com.tngtech.archunit.lang.syntax.ArchRuleDefinition.classes
import com.tngtech.archunit.lang.syntax.ArchRuleDefinition.noClasses

/** Hexagonal architecture rules, checked for every module of the back-end. */
@AnalyzeClasses(packages = ["com.fleetlogistics"], importOptions = [ImportOption.DoNotIncludeTests::class])
class ArchitectureTest {

    private companion object {
        const val CONTRACTS = "com.fleetlogistics.contracts.."

        val FRAMEWORKS = arrayOf(
            "org.springframework..",
            "jakarta.persistence..",
            "org.hibernate..",
            "org.apache.kafka..",
            "tools.jackson..",
            "com.fasterxml.jackson..",
        )
    }

    @ArchTest
    val `domain depends only on itself and the standard library`: ArchRule =
        classes().that().resideInAPackage("..domain..")
            .should().onlyDependOnClassesThat()
            .resideInAnyPackage("..domain..", "java..", "kotlin..", "org.jetbrains.annotations..")

    @ArchTest
    val `domain does not depend on frameworks`: ArchRule =
        noClasses().that().resideInAPackage("..domain..")
            .should().dependOnClassesThat().resideInAnyPackage(*FRAMEWORKS)

    @ArchTest
    val `application depends only on domain`: ArchRule =
        classes().that().resideInAPackage("..application..")
            .should().onlyDependOnClassesThat()
            .resideInAnyPackage("..application..", "..domain..", "java..", "kotlin..", "org.jetbrains.annotations..")

    @ArchTest
    val `only adapters depend on frameworks`: ArchRule =
        noClasses().that().resideOutsideOfPackages("..adapters..", "com.fleetlogistics")
            .should().dependOnClassesThat().resideInAnyPackage(*FRAMEWORKS)

    /** Classes generated from contracts/schemas describe Kafka messages: only Kafka adapters translate them. */
    @ArchTest
    val `only Kafka adapters use the classes generated from the contracts`: ArchRule =
        noClasses().that().resideOutsideOfPackages(CONTRACTS, "..adapters..kafka..")
            .should().dependOnClassesThat().resideInAPackage(CONTRACTS)

    @ArchTest
    val `domain and application do not depend on adapters`: ArchRule =
        noClasses().that().resideInAnyPackage("..domain..", "..application..")
            .should().dependOnClassesThat().resideInAPackage("..adapters..")
}
