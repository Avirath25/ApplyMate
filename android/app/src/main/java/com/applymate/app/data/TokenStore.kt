package com.applymate.app.data

import android.content.Context
import android.content.SharedPreferences
import androidx.security.crypto.EncryptedSharedPreferences
import androidx.security.crypto.MasterKey
import com.applymate.app.BuildConfig
import java.net.URI

class TokenStore(context: Context) {
    private val masterKey = MasterKey.Builder(context)
        .setKeyScheme(MasterKey.KeyScheme.AES256_GCM)
        .build()

    private val prefs: SharedPreferences = EncryptedSharedPreferences.create(
        context,
        "applymate_secure_prefs",
        masterKey,
        EncryptedSharedPreferences.PrefKeyEncryptionScheme.AES256_SIV,
        EncryptedSharedPreferences.PrefValueEncryptionScheme.AES256_GCM
    )

    fun saveSession(accessToken: String, refreshToken: String, email: String, fullName: String) {
        prefs.edit()
            .putString(KEY_ACCESS_TOKEN, accessToken)
            .putString(KEY_REFRESH_TOKEN, refreshToken)
            .putString(KEY_USER_EMAIL, email)
            .putString(KEY_USER_NAME, fullName)
            .apply()
    }

    fun getAccessToken(): String? = prefs.getString(KEY_ACCESS_TOKEN, null)
    fun getRefreshToken(): String? = prefs.getString(KEY_REFRESH_TOKEN, null)
    fun getUserEmail(): String? = prefs.getString(KEY_USER_EMAIL, null)
    fun getUserName(): String? = prefs.getString(KEY_USER_NAME, null)

    fun setApiBaseUrl(url: String): Boolean {
        val normalized = normalizeUrl(url)
        if (!isValidApiUrl(normalized, requireHttps = !BuildConfig.DEBUG)) {
            return false
        }
        prefs.edit().putString(KEY_API_BASE_URL, normalized).apply()
        return true
    }

    fun getApiBaseUrl(): String {
        val stored = prefs.getString(KEY_API_BASE_URL, null)?.let { normalizeUrl(it) }.orEmpty()
        if (stored.isNotBlank()) {
            if (BuildConfig.DEBUG || isValidApiUrl(stored, requireHttps = true)) {
                return stored
            }
        }
        return normalizeUrl(DEFAULT_API_BASE_URL)
    }

    fun hasValidServerUrl(): Boolean =
        isValidApiUrl(getApiBaseUrl(), requireHttps = !BuildConfig.DEBUG)

    fun isLoggedIn(): Boolean = !getAccessToken().isNullOrBlank()

    fun clearSession() {
        prefs.edit()
            .remove(KEY_ACCESS_TOKEN)
            .remove(KEY_REFRESH_TOKEN)
            .remove(KEY_USER_EMAIL)
            .remove(KEY_USER_NAME)
            .apply()
    }

    companion object {
        // Configured per build type via BuildConfig (debug: emulator localhost; release: HTTPS prod URL or empty)
        val DEFAULT_API_BASE_URL: String = BuildConfig.API_BASE_URL
        private const val KEY_ACCESS_TOKEN = "access_token"
        private const val KEY_REFRESH_TOKEN = "refresh_token"
        private const val KEY_USER_EMAIL = "user_email"
        private const val KEY_USER_NAME = "user_name"
        private const val KEY_API_BASE_URL = "api_base_url"

        private val PRIVATE_172_REGEX = Regex("""^172\.(1[6-9]|2\d|3[01])\.""")

        fun normalizeUrl(raw: String): String {
            val trimmed = raw.trim()
            if (trimmed.isEmpty()) return ""
            return if (trimmed.endsWith("/")) trimmed else "$trimmed/"
        }

        fun isValidApiUrl(raw: String, requireHttps: Boolean): Boolean {
            val normalized = normalizeUrl(raw)
            if (normalized.isEmpty()) return false
            return try {
                val uri = URI(normalized)
                val scheme = uri.scheme?.lowercase().orEmpty()
                val host = uri.host?.lowercase().orEmpty()
                if (host.isBlank()) return false
                if (requireHttps) {
                    if (scheme != "https") return false
                    if (isLocalOrPrivateHost(host)) return false
                    true
                } else {
                    scheme == "http" || scheme == "https"
                }
            } catch (_: Exception) {
                false
            }
        }

        fun isLocalOrPrivateHost(host: String): Boolean {
            val h = host.lowercase()
            return h == "localhost" ||
                h == "127.0.0.1" ||
                h == "10.0.2.2" ||
                h == "::1" ||
                h.startsWith("192.168.") ||
                h.startsWith("10.") ||
                PRIVATE_172_REGEX.containsMatchIn(h)
        }
    }
}
