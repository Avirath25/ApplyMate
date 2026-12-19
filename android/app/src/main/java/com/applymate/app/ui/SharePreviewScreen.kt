package com.applymate.app.ui

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Close
import androidx.compose.material.icons.filled.Description
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import coil.compose.AsyncImage
import com.applymate.app.data.ApiService
import com.applymate.app.data.CaptureMessageRequest
import com.applymate.app.share.ShareParser
import com.applymate.app.share.SharePayload
import kotlinx.coroutines.launch
import okhttp3.MediaType.Companion.toMediaTypeOrNull
import okhttp3.MultipartBody
import okhttp3.RequestBody.Companion.asRequestBody
import okhttp3.RequestBody.Companion.toRequestBody

@Composable
fun SharePreviewScreen(
    payload: SharePayload,
    api: ApiService,
    onAnalysisComplete: (opportunityId: String?) -> Unit,
    onAddMoreContent: () -> Unit,
    onCancel: () -> Unit
) {
    val scope = rememberCoroutineScope()
    var editableText by remember(payload) { mutableStateOf(payload.text) }
    var attachments by remember(payload) { mutableStateOf(payload.attachments) }
    var analyzing by remember { mutableStateOf(false) }
    var errorMsg by remember { mutableStateOf<String?>(null) }

    val urls = remember(editableText) { ShareParser.extractUrls(editableText) }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .padding(16.dp)
            .verticalScroll(rememberScrollState()),
        verticalArrangement = Arrangement.spacedBy(12.dp)
    ) {
        Text("Share Capture Preview", style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.Bold)
        Text(
            "Review and edit the shared content before ApplyMate analyzes it.",
            style = MaterialTheme.typography.bodySmall,
            color = MaterialTheme.colorScheme.onSurfaceVariant
        )

        if (payload.errors.isNotEmpty()) {
            Card(colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.errorContainer)) {
                Column(Modifier.padding(12.dp)) {
                    payload.errors.forEach { Text("• $it", style = MaterialTheme.typography.bodySmall) }
                }
            }
        }

        OutlinedTextField(
            value = editableText,
            onValueChange = { editableText = it },
            label = { Text("Captured Text / Placement Announcement") },
            minLines = 5,
            modifier = Modifier.fillMaxWidth()
        )

        if (urls.isNotEmpty()) {
            Card(modifier = Modifier.fillMaxWidth()) {
                Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                    Text("Extracted URLs (${urls.size})", fontWeight = FontWeight.SemiBold, style = MaterialTheme.typography.labelLarge)
                    urls.forEach { Text(it, style = MaterialTheme.typography.bodySmall) }
                }
            }
        }

        if (attachments.isNotEmpty()) {
            Text("Attachments (${attachments.size})", fontWeight = FontWeight.SemiBold)
            attachments.forEach { att ->
                Card(modifier = Modifier.fillMaxWidth()) {
                    Row(
                        modifier = Modifier.padding(10.dp),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(10.dp)
                    ) {
                        if (att.isImage) {
                            AsyncImage(
                                model = att.cachedFile,
                                contentDescription = att.displayName,
                                modifier = Modifier.size(56.dp),
                                contentScale = ContentScale.Crop
                            )
                        } else {
                            Icon(Icons.Default.Description, contentDescription = null, modifier = Modifier.size(36.dp))
                        }
                        Column(Modifier.weight(1f)) {
                            Text(att.displayName, fontWeight = FontWeight.Medium, style = MaterialTheme.typography.bodyMedium)
                            Text("${att.mimeType} • ${att.sizeBytes / 1024} KB", style = MaterialTheme.typography.bodySmall)
                            att.extractionError?.let {
                                Text(it, color = MaterialTheme.colorScheme.error, style = MaterialTheme.typography.labelSmall)
                            }
                        }
                        IconButton(onClick = {
                            att.cachedFile.delete()
                            attachments = attachments.filterNot { it.id == att.id }
                        }) {
                            Icon(Icons.Default.Close, contentDescription = "Remove attachment")
                        }
                    }
                }
            }
        }

        errorMsg?.let {
            Text(it, color = MaterialTheme.colorScheme.error, style = MaterialTheme.typography.bodySmall)
        }

        if (analyzing) {
            LinearProgressIndicator(modifier = Modifier.fillMaxWidth())
        }

        Button(
            onClick = {
                scope.launch {
                    analyzing = true
                    errorMsg = null
                    try {
                        val resp = if (attachments.isNotEmpty()) {
                            val parts = attachments.map { att ->
                                val reqFile = att.cachedFile.asRequestBody(att.mimeType.toMediaTypeOrNull())
                                MultipartBody.Part.createFormData("files", att.displayName, reqFile)
                            }
                            api.captureFiles(
                                files = parts,
                                notesText = editableText.toRequestBody("text/plain".toMediaTypeOrNull()),
                                source = "android_share".toRequestBody("text/plain".toMediaTypeOrNull())
                            )
                        } else {
                            if (editableText.trim().length < 3) {
                                errorMsg = "Please enter or share some text or URL first."
                                analyzing = false
                                return@launch
                            }
                            api.captureMessage(CaptureMessageRequest(editableText.trim(), "android_share"))
                        }

                        if (resp.isSuccessful && resp.body() != null) {
                            val body = resp.body()!!
                            attachments.forEach { it.cachedFile.delete() }
                            val firstId = body.opportunities.firstOrNull()?.id
                            onAnalysisComplete(firstId)
                        } else {
                            errorMsg = "Analysis failed (code ${resp.code()})."
                        }
                    } catch (e: Exception) {
                        errorMsg = "Network error while analyzing. Check connection and retry."
                    } finally {
                        analyzing = false
                    }
                }
            },
            enabled = !analyzing,
            modifier = Modifier.fillMaxWidth()
        ) {
            Text(if (analyzing) "Analyzing Opportunity..." else "Analyze Opportunity")
        }

        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            OutlinedButton(onClick = onAddMoreContent, modifier = Modifier.weight(1f)) {
                Text("Add More")
            }
            OutlinedButton(onClick = {
                attachments.forEach { it.cachedFile.delete() }
                onCancel()
            }, modifier = Modifier.weight(1f)) {
                Text("Cancel")
            }
        }
    }
}
