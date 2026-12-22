plugins {
	// Lets Gradle download the Java toolchain (Java 25) if no matching JDK is installed locally.
	id("org.gradle.toolchains.foojay-resolver-convention") version "1.0.0"
}

rootProject.name = "backend"
