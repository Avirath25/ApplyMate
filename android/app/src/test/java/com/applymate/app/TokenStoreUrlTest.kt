package com.applymate.app

import com.applymate.app.data.TokenStore
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class TokenStoreUrlTest {
    @Test
    fun releaseUrlValidation_rejectsHttpLocalhostAndPrivateIps() {
        assertFalse(TokenStore.isValidApiUrl("", requireHttps = true))
        assertFalse(TokenStore.isValidApiUrl("http://example.com/api/", requireHttps = true))
        assertFalse(TokenStore.isValidApiUrl("https://localhost:8000/api/", requireHttps = true))
        assertFalse(TokenStore.isValidApiUrl("https://127.0.0.1:8000/api/", requireHttps = true))
        assertFalse(TokenStore.isValidApiUrl("https://10.0.2.2:8000/api/", requireHttps = true))
        assertFalse(TokenStore.isValidApiUrl("https://192.168.1.20:8000/api/", requireHttps = true))
        assertFalse(TokenStore.isValidApiUrl("https://10.0.0.5:8000/api/", requireHttps = true))
        assertFalse(TokenStore.isValidApiUrl("https://172.16.0.10:8000/api/", requireHttps = true))
    }

    @Test
    fun releaseUrlValidation_acceptsPublicHttps() {
        assertTrue(TokenStore.isValidApiUrl("https://api.applymate.example/api/", requireHttps = true))
        assertTrue(TokenStore.isValidApiUrl("https://applymate.onrender.com/api", requireHttps = true))
    }

    @Test
    fun debugUrlValidation_allowsEmulatorLocalhost() {
        assertTrue(TokenStore.isValidApiUrl("http://10.0.2.2:8000/api/", requireHttps = false))
    }
}
