import net.pwall.json.kotlin.codegen.gradle.JSONSchemaCodegen
import net.pwall.json.kotlin.codegen.gradle.JSONSchemaCodegenPlugin

buildscript {
	repositories {
		mavenCentral()
	}
	dependencies {
		classpath("net.pwall.json:json-kotlin-gradle:0.121")
	}
}

plugins {
	kotlin("jvm") version "2.4.21"
	kotlin("plugin.spring") version "2.4.21"
	id("org.springframework.boot") version "4.2.1"
	id("io.spring.dependency-management") version "1.1.7"
	kotlin("plugin.jpa") version "2.4.21"
	id("com.diffplug.spotless") version "8.12.0"
}

group = "com.fleetlogistics"
version = "0.0.1-SNAPSHOT"

java {
	toolchain {
		languageVersion = JavaLanguageVersion.of(25)
	}
}

repositories {
	mavenCentral()
}

dependencies {
	implementation("org.springframework.boot:spring-boot-starter-data-jpa")
	implementation("org.springframework.boot:spring-boot-starter-flyway")
	implementation("org.springframework.boot:spring-boot-starter-kafka")
	implementation("org.springframework.boot:spring-boot-starter-webmvc")
	implementation("org.flywaydb:flyway-database-postgresql")
	implementation("org.jetbrains.kotlin:kotlin-reflect")
	implementation("tools.jackson.module:jackson-module-kotlin")
	runtimeOnly("org.postgresql:postgresql")
	testImplementation("org.springframework.boot:spring-boot-starter-data-jpa-test")
	testImplementation("org.springframework.boot:spring-boot-starter-flyway-test")
	testImplementation("org.springframework.boot:spring-boot-starter-kafka-test")
	testImplementation("org.springframework.boot:spring-boot-starter-webmvc-test")
	testImplementation("org.springframework.boot:spring-boot-testcontainers")
	testImplementation("org.jetbrains.kotlin:kotlin-test-junit5")
	testImplementation("org.testcontainers:testcontainers-junit-jupiter")
	testImplementation("org.testcontainers:testcontainers-kafka")
	testImplementation("org.testcontainers:testcontainers-postgresql")
	testImplementation("org.awaitility:awaitility-kotlin")
	testImplementation("io.mockk:mockk:1.14.13")
	testImplementation("com.tngtech.archunit:archunit-junit5:1.5.1")
	testImplementation("com.networknt:json-schema-validator:3.0.9")
	testRuntimeOnly("org.junit.platform:junit-platform-launcher")
}

// Message classes generated from the JSON Schemas of contracts/ (source of truth) into build/generated-sources/kotlin.
// One class per schema (EnvelopeV1 included: the message schemas reference its fields).
val contractSchemas = layout.projectDirectory.dir("../contracts/schemas")

apply<JSONSchemaCodegenPlugin>()

configure<JSONSchemaCodegen> {
	packageName.set("com.fleetlogistics.contracts")
	generatorComment.set("Generated from contracts/schemas during the Gradle build: edit the schemas, not this file.")
	inputs {
		inputFile(contractSchemas.asFile)
	}
}

val generateContracts = tasks.named("generate") {
	group = "contracts"
	description = "Generates the Kotlin message classes from contracts/schemas."
	inputs.files(fileTree(contractSchemas)).withPathSensitivity(PathSensitivity.RELATIVE)
	outputs.dir(layout.buildDirectory.dir("generated-sources/kotlin"))
}

sourceSets.main {
	kotlin.srcDir(generateContracts)
}

kotlin {
	compilerOptions {
		freeCompilerArgs.addAll("-Xjsr305=strict")
	}
}

// Kotlin formatting with ktlint (IntelliJ IDEA style, the least intrusive one); `check` fails on unformatted code.
// `./gradlew spotlessApply` formats everything; `-PspotlessIdeHook=<file>` formats one file (Claude Code hook).
spotless {
	kotlin {
		target("src/**/*.kt")
		ktlint("1.8.0").editorConfigOverride(
			mapOf(
				"ktlint_code_style" to "intellij_idea",
				"max_line_length" to "120",
				// ArchUnit rules are properties named in backticks (`domain depends only on itself`).
				"ktlint_standard_property-naming" to "disabled",
			),
		)
	}
}

tasks.withType<Test> {
	useJUnitPlatform()
	// MockK attaches a Java agent at runtime.
	jvmArgs("-XX:+EnableDynamicAgentLoading")

	// Contract tests validate messages against the JSON Schemas of contracts/.
	inputs.dir(contractSchemas).withPathSensitivity(PathSensitivity.RELATIVE).withPropertyName("contractSchemas")
	systemProperty("contracts.schemas.dir", contractSchemas.asFile.absolutePath)

	// Testcontainers with Colima: when DOCKER_HOST is not set, point to the Colima socket
	// (if present) and mount the Docker socket as seen from inside the Colima VM.
	val colimaSocket = file("${System.getProperty("user.home")}/.colima/default/docker.sock")
	if (System.getenv("DOCKER_HOST") == null && colimaSocket.exists()) {
		environment("DOCKER_HOST", "unix://${colimaSocket.absolutePath}")
		environment("TESTCONTAINERS_DOCKER_SOCKET_OVERRIDE", "/var/run/docker.sock")
	}
}
