import java.io.FileInputStream
import java.net.URI
import java.util.Properties

plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
    id("org.jetbrains.kotlin.plugin.compose")
}

// Load local, untracked signing & release properties if present
val keystoreProperties = Properties()
val keystorePropertiesFile = rootProject.file("keystore.properties")
if (keystorePropertiesFile.exists()) {
    FileInputStream(keystorePropertiesFile).use { keystoreProperties.load(it) }
}

val localProperties = Properties()
val localPropertiesFile = rootProject.file("local.properties")
if (localPropertiesFile.exists()) {
    FileInputStream(localPropertiesFile).use { localProperties.load(it) }
}

fun resolveConfig(propName: String, envName: String): String? {
    val fromKeystore = keystoreProperties.getProperty(propName)?.trim()?.takeIf { it.isNotEmpty() }
    val fromGradle = (project.findProperty(propName) as? String)?.trim()?.takeIf { it.isNotEmpty() }
    val fromLocal = localProperties.getProperty(propName)?.trim()?.takeIf { it.isNotEmpty() }
    val fromEnv = System.getenv(envName)?.trim()?.takeIf { it.isNotEmpty() }
    return fromKeystore ?: fromGradle ?: fromLocal ?: fromEnv
}

val releaseStoreFilePath = resolveConfig("storeFile", "APPLYMATE_KEYSTORE_PATH")
val releaseStorePassword = resolveConfig("storePassword", "APPLYMATE_KEYSTORE_PASSWORD")
val releaseKeyAlias = resolveConfig("keyAlias", "APPLYMATE_KEY_ALIAS")
val releaseKeyPassword = resolveConfig("keyPassword", "APPLYMATE_KEY_PASSWORD")

val hasReleaseSigning = !releaseStoreFilePath.isNullOrBlank() &&
    !releaseStorePassword.isNullOrBlank() &&
    !releaseKeyAlias.isNullOrBlank() &&
    !releaseKeyPassword.isNullOrBlank() &&
    file(releaseStoreFilePath).exists()

val rawReleaseApiUrl = resolveConfig("RELEASE_API_BASE_URL", "APPLYMATE_API_BASE_URL").orEmpty()
val releaseApiBaseUrl = if (rawReleaseApiUrl.isNotBlank()) {
    val normalized = if (rawReleaseApiUrl.endsWith("/")) rawReleaseApiUrl else "$rawReleaseApiUrl/"
    val uri = URI(normalized)
    val host = uri.host?.lowercase().orEmpty()
    val isPrivateOrLocal = host == "localhost" ||
        host == "127.0.0.1" ||
        host == "10.0.2.2" ||
        host.startsWith("192.168.") ||
        host.startsWith("10.") ||
        Regex("""^172\.(1[6-9]|2\d|3[01])\.""").containsMatchIn(host)
    if (uri.scheme?.lowercase() != "https" || host.isBlank() || isPrivateOrLocal) {
        throw GradleException(
            "Invalid RELEASE_API_BASE_URL '$rawReleaseApiUrl'. Release builds require a public HTTPS URL (no http://, localhost, 127.0.0.1, 10.0.2.2, or private LAN IP)."
        )
    }
    normalized
} else {
    ""
}

android {
    namespace = "com.applymate.app"
    compileSdk = 35

    defaultConfig {
        applicationId = "com.applymate.app"
        minSdk = 26
        targetSdk = 35
        versionCode = 1
        versionName = "1.0.0"

        testInstrumentationRunner = "androidx.test.runner.AndroidJUnitRunner"
    }

    signingConfigs {
        if (hasReleaseSigning) {
            create("release") {
                storeFile = file(releaseStoreFilePath!!)
                storePassword = releaseStorePassword
                keyAlias = releaseKeyAlias
                keyPassword = releaseKeyPassword
            }
        }
    }

    buildTypes {
        debug {
            // Local emulator alias for FastAPI development only
            buildConfigField("String", "API_BASE_URL", "\"http://10.0.2.2:8000/api/\"")
        }
        release {
            // Configurable public HTTPS production URL (never defaults to localhost/LAN IP)
            buildConfigField("String", "API_BASE_URL", "\"$releaseApiBaseUrl\"")
            if (hasReleaseSigning) {
                signingConfig = signingConfigs.getByName("release")
            }
            // Kept disabled until R8 rules are verified end-to-end against a live HTTPS backend
            isMinifyEnabled = false
            isShrinkResources = false
            proguardFiles(
                getDefaultProguardFile("proguard-android-optimize.txt"),
                "proguard-rules.pro"
            )
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    kotlinOptions {
        jvmTarget = "17"
    }

    buildFeatures {
        compose = true
        buildConfig = true
    }
}

dependencies {
    val composeBom = platform("androidx.compose:compose-bom:2024.11.00")
    implementation(composeBom)
    implementation("androidx.compose.ui:ui")
    implementation("androidx.compose.ui:ui-graphics")
    implementation("androidx.compose.ui:ui-tooling-preview")
    implementation("androidx.compose.material3:material3")
    implementation("androidx.compose.material:material-icons-extended")
    implementation("androidx.activity:activity-compose:1.9.3")
    implementation("androidx.lifecycle:lifecycle-runtime-ktx:2.8.7")
    implementation("androidx.navigation:navigation-compose:2.8.4")

    // Networking
    implementation("com.squareup.retrofit2:retrofit:2.11.0")
    implementation("com.squareup.retrofit2:converter-gson:2.11.0")
    implementation("com.squareup.okhttp3:okhttp:4.12.0")
    implementation("com.squareup.okhttp3:logging-interceptor:4.12.0")

    // Keystore-backed encrypted token storage
    implementation("androidx.security:security-crypto:1.1.0-alpha06")

    // Credential Manager for saving/autofilling email & password on device
    implementation("androidx.credentials:credentials:1.3.0")
    implementation("androidx.credentials:credentials-play-services-auth:1.3.0")

    // On-device OCR for shared screenshots
    implementation("com.google.mlkit:text-recognition:16.0.1")

    // Image loading
    implementation("io.coil-kt:coil-compose:2.7.0")

    testImplementation("junit:junit:4.13.2")
}
