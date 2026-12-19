package com.applymate.app

import com.applymate.app.share.ShareParser
import org.junit.Assert.assertEquals
import org.junit.Test

class ShareParserTest {
    @Test
    fun extractUrls_handlesMultipleAndTrailingPunctuation() {
        val text = "Apply at https://example.com/apply, or check https://careers.acme.io/role)."
        val urls = ShareParser.extractUrls(text)
        assertEquals(
            listOf("https://example.com/apply", "https://careers.acme.io/role"),
            urls
        )
    }

    @Test
    fun extractUrls_returnsEmptyWhenNonePresent() {
        val urls = ShareParser.extractUrls("No links in this announcement.")
        assertEquals(emptyList<String>(), urls)
    }
}
