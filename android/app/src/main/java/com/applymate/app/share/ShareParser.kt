package com.applymate.app.share

import android.content.Context
import android.content.Intent
import android.net.Uri
import android.provider.OpenableColumns
import com.google.mlkit.vision.common.InputImage
import com.google.mlkit.vision.text.TextRecognition
import com.google.mlkit.vision.text.latin.TextRecognizerOptions
import kotlinx.coroutines.suspendCancellableCoroutine
import java.io.File
import java.util.UUID
import kotlin.coroutines.resume

data class SharedAttachment(
    val id: String = UUID.randomUUID().toString(),
    val uri: Uri,
    val cachedFile: File,
    val displayName: String,
    val mimeType: String,
    val sizeBytes: Long,
    val isImage: Boolean,
    val ocrText: String? = null,
    val extractionError: String? = null
)

data class SharePayload(
    val text: String = "",
    val urls: List<String> = emptyList(),
    val attachments: List<SharedAttachment> = emptyList(),
    val sourceAppHint: String? = null,
    val errors: List<String> = emptyList()
)

object ShareParser {
    private const val MAX_FILE_BYTES = 10L * 1024L * 1024L // 10 MB
    private val ALLOWED_MIMES = setOf(
        "application/pdf",
        "text/plain",
        "image/jpeg",
        "image/png",
        "image/webp"
    )

    fun extractUrls(text: String): List<String> {
        val regex = Regex("""https?://[^\s<>"'\)\]]+""")
        return regex.findAll(text).map { it.value.trimEnd('.', ',', ';', ':') }.distinct().toList()
    }

    suspend fun parseIntent(context: Context, intent: Intent?): SharePayload? {
        if (intent == null) return null
        val action = intent.action ?: return null
        if (action != Intent.ACTION_SEND && action != Intent.ACTION_SEND_MULTIPLE) return null

        val sharedText = intent.getStringExtra(Intent.EXTRA_TEXT)?.trim().orEmpty()
        val uris = mutableListOf<Uri>()

        if (action == Intent.ACTION_SEND) {
            @Suppress("DEPRECATION")
            val singleUri = intent.getParcelableExtra<Uri>(Intent.EXTRA_STREAM)
            if (singleUri != null) uris.add(singleUri)
        } else {
            @Suppress("DEPRECATION")
            val multiUris = intent.getParcelableArrayListExtra<Uri>(Intent.EXTRA_STREAM)
            if (multiUris != null) uris.addAll(multiUris)
        }

        val attachments = mutableListOf<SharedAttachment>()
        val errors = mutableListOf<String>()

        for (uri in uris.take(10)) {
            val result = copyAndInspectUri(context, uri)
            if (result.first != null) {
                attachments.add(result.first!!)
            } else if (result.second != null) {
                errors.add(result.second!!)
            }
        }

        val combinedText = buildString {
            if (sharedText.isNotEmpty()) append(sharedText)
            val ocrParts = attachments.mapNotNull { it.ocrText?.takeIf { t -> t.isNotBlank() } }
            if (ocrParts.isNotEmpty()) {
                if (isNotEmpty()) append("\n\n")
                append(ocrParts.joinToString("\n\n"))
            }
        }

        return SharePayload(
            text = combinedText,
            urls = extractUrls(combinedText),
            attachments = attachments,
            sourceAppHint = intent.`package`,
            errors = errors
        )
    }

    suspend fun copyAndInspectUri(context: Context, uri: Uri): Pair<SharedAttachment?, String?> {
        return try {
            val resolver = context.contentResolver
            val mime = resolver.getType(uri) ?: "application/octet-stream"
            val isSupported = ALLOWED_MIMES.contains(mime) || mime.startsWith("image/")
            if (!isSupported) {
                return null to "Unsupported file type ($mime)."
            }

            var displayName = "shared_file"
            var sizeBytes = -1L
            resolver.query(uri, null, null, null, null)?.use { cursor ->
                if (cursor.moveToFirst()) {
                    val nameIdx = cursor.getColumnIndex(OpenableColumns.DISPLAY_NAME)
                    val sizeIdx = cursor.getColumnIndex(OpenableColumns.SIZE)
                    if (nameIdx >= 0) displayName = cursor.getString(nameIdx) ?: displayName
                    if (sizeIdx >= 0) sizeBytes = cursor.getLong(sizeIdx)
                }
            }

            if (sizeBytes > MAX_FILE_BYTES) {
                return null to "$displayName exceeds the 10 MB limit."
            }

            val cacheSubDir = File(context.cacheDir, "shared_tmp").apply { mkdirs() }
            val ext = when {
                mime == "application/pdf" -> ".pdf"
                mime == "image/png" -> ".png"
                mime == "image/webp" -> ".webp"
                mime.startsWith("image/") -> ".jpg"
                else -> ".txt"
            }
            val destFile = File(cacheSubDir, "${UUID.randomUUID()}$ext")

            resolver.openInputStream(uri)?.use { input ->
                destFile.outputStream().use { output ->
                    val copied = input.copyTo(output)
                    if (copied > MAX_FILE_BYTES) {
                        destFile.delete()
                        return null to "$displayName exceeds the 10 MB limit."
                    }
                    sizeBytes = copied
                }
            } ?: return null to "Unable to open $displayName (permission denied or expired URI)."

            if (!validateMagicBytes(destFile, mime)) {
                destFile.delete()
                return null to "$displayName failed content validation."
            }

            val isImage = mime.startsWith("image/")
            var ocrText: String? = null
            var ocrError: String? = null
            if (isImage) {
                val (text, err) = runOcrOnImage(context, Uri.fromFile(destFile))
                ocrText = text
                ocrError = err
            }

            SharedAttachment(
                uri = uri,
                cachedFile = destFile,
                displayName = displayName,
                mimeType = mime,
                sizeBytes = sizeBytes,
                isImage = isImage,
                ocrText = ocrText,
                extractionError = ocrError
            ) to null
        } catch (se: SecurityException) {
            null to "Missing permission to read shared file."
        } catch (e: Exception) {
            null to (e.message ?: "Failed to read shared attachment.")
        }
    }

    private fun validateMagicBytes(file: File, mime: String): Boolean {
        val header = ByteArray(12)
        val read = file.inputStream().use { it.read(header) }
        if (read <= 0) return false
        return when {
            mime == "application/pdf" ->
                read >= 5 && String(header, 0, 5) == "%PDF-"
            mime == "image/png" ->
                read >= 4 && header[0] == 0x89.toByte() && header[1] == 0x50.toByte()
            mime == "image/jpeg" ->
                read >= 3 && header[0] == 0xFF.toByte() && header[1] == 0xD8.toByte()
            mime == "image/webp" ->
                read >= 12 && String(header, 0, 4) == "RIFF" && String(header, 8, 4) == "WEBP"
            else -> true
        }
    }

    private suspend fun runOcrOnImage(context: Context, fileUri: Uri): Pair<String?, String?> =
        suspendCancellableCoroutine { cont ->
            try {
                val image = InputImage.fromFilePath(context, fileUri)
                val recognizer = TextRecognition.getClient(TextRecognizerOptions.DEFAULT_OPTIONS)
                recognizer.process(image)
                    .addOnSuccessListener { visionText ->
                        val extracted = visionText.text.trim()
                        if (extracted.isEmpty()) {
                            cont.resume(null to "No readable text detected in screenshot.")
                        } else {
                            cont.resume(extracted to null)
                        }
                    }
                    .addOnFailureListener {
                        cont.resume(null to "OCR text extraction unavailable for this image.")
                    }
            } catch (e: Exception) {
                cont.resume(null to "Could not process image for OCR.")
            }
        }
}
