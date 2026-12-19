package com.applymate.app.ui

import android.content.Intent
import android.net.Uri
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import com.applymate.app.data.*
import com.applymate.app.share.ShareParser
import com.applymate.app.share.SharePayload
import kotlinx.coroutines.launch

@Composable
fun DashboardScreen(
    api: ApiService,
    userName: String,
    onOpenInbox: () -> Unit,
    onOpenCapture: () -> Unit,
    onOpenOpportunity: (String) -> Unit
) {
    var stats by remember { mutableStateOf<AppStatsDto?>(null) }
    var inbox by remember { mutableStateOf<List<InboxOpportunityDto>>(emptyList()) }
    var completion by remember { mutableStateOf(0) }
    var loading by remember { mutableStateOf(true) }

    LaunchedEffect(Unit) {
        try {
            api.getApplicationStats().body()?.let { stats = it }
            api.listInbox().body()?.let { inbox = it }
            api.getProfileCompletion().body()?.let { completion = it.completionPercentage }
        } catch (_: Exception) {
        } finally {
            loading = false
        }
    }

    val eligibleCount = inbox.count { it.eligibilityResult?.status == "Eligible" }
    val possiblyCount = inbox.count { it.eligibilityResult?.status == "Possibly Eligible" }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .padding(16.dp)
            .verticalScroll(rememberScrollState()),
        verticalArrangement = Arrangement.spacedBy(12.dp)
    ) {
        Text("Welcome, ${userName.ifBlank { "Student" }}", style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.Bold)
        Text("Profile Readiness: $completion%", style = MaterialTheme.typography.bodyMedium)
        LinearProgressIndicator(progress = { completion / 100f }, modifier = Modifier.fillMaxWidth())

        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            StatTile("Inbox", inbox.size.toString(), Modifier.weight(1f))
            StatTile("Eligible", eligibleCount.toString(), Modifier.weight(1f))
            StatTile("Possible", possiblyCount.toString(), Modifier.weight(1f))
            StatTile("Applied", (stats?.totalApplications ?: 0).toString(), Modifier.weight(1f))
        }

        Card(
            colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.primaryContainer),
            modifier = Modifier.fillMaxWidth()
        ) {
            Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                Text("Share to ApplyMate", fontWeight = FontWeight.Bold)
                Text(
                    "In WhatsApp, Telegram, Gmail, or Chrome: tap Share → ApplyMate to analyze any placement notice instantly.",
                    style = MaterialTheme.typography.bodySmall
                )
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    Button(onClick = onOpenCapture) { Text("Manual Capture") }
                    OutlinedButton(onClick = onOpenInbox) { Text("Open Inbox") }
                }
            }
        }

        Text("Recent Opportunities", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.SemiBold)
        if (loading) {
            CircularProgressIndicator()
        } else if (inbox.isEmpty()) {
            Text("No opportunities yet. Share one from WhatsApp or use Manual Capture.", style = MaterialTheme.typography.bodySmall)
        } else {
            inbox.take(5).forEach { opp ->
                OpportunityCard(opp = opp, onClick = { onOpenOpportunity(opp.id) })
            }
        }
    }
}

@Composable
fun StatTile(label: String, value: String, modifier: Modifier = Modifier) {
    Card(modifier = modifier) {
        Column(Modifier.padding(12.dp)) {
            Text(value, style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.Bold)
            Text(label, style = MaterialTheme.typography.labelSmall)
        }
    }
}

@Composable
fun InboxScreen(
    api: ApiService,
    onOpenOpportunity: (String) -> Unit,
    onOpenCapture: () -> Unit
) {
    val scope = rememberCoroutineScope()
    var items by remember { mutableStateOf<List<InboxOpportunityDto>>(emptyList()) }
    var filter by remember { mutableStateOf("All") }
    var search by remember { mutableStateOf("") }
    var sortBy by remember { mutableStateOf("Newest") }
    var loading by remember { mutableStateOf(true) }

    fun reload() {
        scope.launch {
            loading = true
            try {
                api.listInbox().body()?.let { items = it }
            } catch (_: Exception) {
            } finally {
                loading = false
            }
        }
    }

    LaunchedEffect(Unit) { reload() }

    val filtered = items
        .filter { opp ->
            val matchesSearch = search.isBlank() ||
                opp.companyName.contains(search, ignoreCase = true) ||
                opp.jobTitle.contains(search, ignoreCase = true)
            val matchesFilter = when (filter) {
                "All" -> true
                "Eligible", "Not Eligible", "Possibly Eligible", "Insufficient Information" ->
                    opp.eligibilityResult?.status == filter
                "New", "Saved", "Applied" -> opp.status == filter
                else -> true
            }
            matchesSearch && matchesFilter
        }
        .let { list ->
            when (sortBy) {
                "Company" -> list.sortedBy { it.companyName.lowercase() }
                "Deadline" -> list.sortedBy { it.deadline ?: "9999-12-31" }
                "Eligibility" -> list.sortedBy { it.eligibilityResult?.status ?: "Z" }
                else -> list
            }
        }

    Column(Modifier.fillMaxSize().padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
            Text("Smart Placement Inbox", style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.Bold)
            TextButton(onClick = onOpenCapture) { Text("+ Capture") }
        }

        OutlinedTextField(
            value = search,
            onValueChange = { search = it },
            label = { Text("Search company or role") },
            singleLine = true,
            modifier = Modifier.fillMaxWidth()
        )

        Row(Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
            listOf("All", "Eligible", "Possibly Eligible", "Not Eligible", "Insufficient Information", "New", "Saved", "Applied")
                .forEach { f ->
                    FilterChip(selected = filter == f, onClick = { filter = f }, label = { Text(f) })
                }
        }

        Row(Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
            Text("Sort:", style = MaterialTheme.typography.labelMedium, modifier = Modifier.padding(top = 8.dp))
            listOf("Newest", "Deadline", "Company", "Eligibility").forEach { s ->
                FilterChip(selected = sortBy == s, onClick = { sortBy = s }, label = { Text(s) })
            }
        }

        if (loading) {
            CircularProgressIndicator()
        } else if (filtered.isEmpty()) {
            Text("No matching opportunities found.", style = MaterialTheme.typography.bodySmall)
        } else {
            LazyColumn(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                items(filtered, key = { it.id }) { opp ->
                    OpportunityCard(opp = opp, onClick = { onOpenOpportunity(opp.id) })
                }
            }
        }
    }
}

@Composable
fun OpportunityCard(opp: InboxOpportunityDto, onClick: () -> Unit) {
    Card(
        modifier = Modifier
            .fillMaxWidth()
            .clickable(onClick = onClick)
    ) {
        Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                Text(opp.companyName, fontWeight = FontWeight.Bold, style = MaterialTheme.typography.titleMedium)
                AssistChip(
                    onClick = onClick,
                    label = { Text(opp.eligibilityResult?.status ?: "Unknown", style = MaterialTheme.typography.labelSmall) }
                )
            }
            Text(opp.jobTitle, style = MaterialTheme.typography.bodyMedium)
            Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                opp.location?.let { Text(it, style = MaterialTheme.typography.bodySmall) }
                opp.salary?.let { Text(it, style = MaterialTheme.typography.bodySmall) }
                opp.deadline?.let { Text("Due: $it", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.error) }
            }
            Text(
                "Status: ${opp.status} • Source: ${opp.source ?: "capture"}",
                style = MaterialTheme.typography.labelSmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant
            )
        }
    }
}

@Composable
fun CaptureScreen(
    onPayloadReady: (SharePayload) -> Unit
) {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    var textInput by remember { mutableStateOf("") }
    var statusMsg by remember { mutableStateOf<String?>(null) }

    val filePicker = rememberLauncherForActivityResult(ActivityResultContracts.GetMultipleContents()) { uris: List<Uri> ->
        if (uris.isEmpty()) return@rememberLauncherForActivityResult
        scope.launch {
            statusMsg = "Reading selected file(s)..."
            val attachments = uris.mapNotNull { ShareParser.copyAndInspectUri(context, it).first }
            val ocrParts = attachments.mapNotNull { it.ocrText?.takeIf { t -> t.isNotBlank() } }
            val combined = buildString {
                if (textInput.isNotBlank()) append(textInput.trim())
                if (ocrParts.isNotEmpty()) {
                    if (isNotEmpty()) append("\n\n")
                    append(ocrParts.joinToString("\n\n"))
                }
            }
            statusMsg = null
            onPayloadReady(
                SharePayload(
                    text = combined,
                    urls = ShareParser.extractUrls(combined),
                    attachments = attachments
                )
            )
        }
    }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .padding(16.dp)
            .verticalScroll(rememberScrollState()),
        verticalArrangement = Arrangement.spacedBy(12.dp)
    ) {
        Text("Manual Placement Capture", style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.Bold)
        Text(
            "Paste a placement message or URL, or upload screenshots and PDFs.",
            style = MaterialTheme.typography.bodySmall
        )

        OutlinedTextField(
            value = textInput,
            onValueChange = { textInput = it },
            label = { Text("Paste placement message or application URL") },
            minLines = 5,
            modifier = Modifier.fillMaxWidth()
        )

        statusMsg?.let { Text(it, style = MaterialTheme.typography.bodySmall) }

        Button(
            onClick = {
                if (textInput.trim().length < 3) {
                    statusMsg = "Please enter a placement message or URL."
                    return@Button
                }
                onPayloadReady(
                    SharePayload(
                        text = textInput.trim(),
                        urls = ShareParser.extractUrls(textInput.trim())
                    )
                )
            },
            modifier = Modifier.fillMaxWidth()
        ) {
            Text("Preview & Analyze Text / URL")
        }

        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            OutlinedButton(onClick = { filePicker.launch("image/*") }, modifier = Modifier.weight(1f)) {
                Text("Upload Screenshot")
            }
            OutlinedButton(onClick = { filePicker.launch("application/pdf") }, modifier = Modifier.weight(1f)) {
                Text("Upload PDF")
            }
        }
    }
}

@Composable
fun OpportunityDetailScreen(
    opportunityId: String,
    api: ApiService,
    onBack: () -> Unit,
    onMarkedApplied: () -> Unit
) {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    var opp by remember { mutableStateOf<InboxOpportunityDto?>(null) }
    var loading by remember { mutableStateOf(true) }
    var showApplyConfirm by remember { mutableStateOf(false) }
    var showEditDialog by remember { mutableStateOf(false) }
    var feedback by remember { mutableStateOf<String?>(null) }

    fun load() {
        scope.launch {
            loading = true
            try {
                api.getInboxOpportunity(opportunityId).body()?.let { opp = it }
            } finally {
                loading = false
            }
        }
    }

    LaunchedEffect(opportunityId) { load() }

    if (loading || opp == null) {
        Box(Modifier.fillMaxSize().padding(24.dp)) {
            if (loading) CircularProgressIndicator() else Text("Opportunity not found.")
        }
        return
    }

    val item = opp!!

    if (showApplyConfirm) {
        AlertDialog(
            onDismissRequest = { showApplyConfirm = false },
            title = { Text("Did you submit the application?") },
            text = { Text("ApplyMate never assumes submission automatically. Confirm to record ${item.companyName} as Applied.") },
            confirmButton = {
                Button(onClick = {
                    scope.launch {
                        api.markApplied(item.id, MarkAppliedRequest("Applied via Android App"))
                        showApplyConfirm = false
                        onMarkedApplied()
                    }
                }) { Text("Yes, Mark Applied") }
            },
            dismissButton = {
                TextButton(onClick = { showApplyConfirm = false }) { Text("Not Yet") }
            }
        )
    }

    if (showEditDialog) {
        var editCompany by remember { mutableStateOf(item.companyName) }
        var editRole by remember { mutableStateOf(item.jobTitle) }
        var editCgpa by remember { mutableStateOf(item.eligibilityRequirements?.minimumCgpa?.toString() ?: "") }
        var editDeadline by remember { mutableStateOf(item.deadline ?: "") }

        AlertDialog(
            onDismissRequest = { showEditDialog = false },
            title = { Text("Edit Extracted Details") },
            text = {
                Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    OutlinedTextField(editCompany, { editCompany = it }, label = { Text("Company") })
                    OutlinedTextField(editRole, { editRole = it }, label = { Text("Job Title") })
                    OutlinedTextField(editCgpa, { editCgpa = it }, label = { Text("Minimum CGPA") })
                    OutlinedTextField(editDeadline, { editDeadline = it }, label = { Text("Deadline") })
                }
            },
            confirmButton = {
                Button(onClick = {
                    scope.launch {
                        val res = api.editInboxOpportunity(
                            item.id,
                            InboxEditRequest(
                                companyName = editCompany,
                                jobTitle = editRole,
                                minimumCgpa = editCgpa.toDoubleOrNull(),
                                deadline = editDeadline.ifBlank { null }
                            )
                        )
                        res.body()?.let { opp = it }
                        showEditDialog = false
                        feedback = "Updated and recalculated eligibility."
                    }
                }) { Text("Save & Recheck") }
            },
            dismissButton = {
                TextButton(onClick = { showEditDialog = false }) { Text("Cancel") }
            }
        )
    }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .padding(16.dp)
            .verticalScroll(rememberScrollState()),
        verticalArrangement = Arrangement.spacedBy(12.dp)
    ) {
        TextButton(onClick = onBack) { Text("← Back to Inbox") }
        Text(item.companyName, style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.Bold)
        Text(item.jobTitle, style = MaterialTheme.typography.titleMedium)

        feedback?.let { Text(it, color = MaterialTheme.colorScheme.primary, style = MaterialTheme.typography.bodySmall) }

        Card(modifier = Modifier.fillMaxWidth()) {
            Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                Text("Eligibility: ${item.eligibilityResult?.status ?: "Unknown"}", fontWeight = FontWeight.Bold)
                item.eligibilityResult?.summary?.let { Text(it, style = MaterialTheme.typography.bodySmall) }
                item.eligibilityResult?.breakdown?.forEach { b ->
                    Text("• ${b.explanation}", style = MaterialTheme.typography.bodySmall)
                }
            }
        }

        Card(modifier = Modifier.fillMaxWidth()) {
            Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                Text("Opportunity Details", fontWeight = FontWeight.SemiBold)
                item.location?.let { Text("Location: $it", style = MaterialTheme.typography.bodySmall) }
                item.salary?.let { Text("Salary/Stipend: $it", style = MaterialTheme.typography.bodySmall) }
                item.deadline?.let { Text("Deadline: $it", style = MaterialTheme.typography.bodySmall) }
                item.eligibilityRequirements?.let { req ->
                    if (req.eligibleBranches.isNotEmpty()) {
                        Text("Branches: ${req.eligibleBranches.joinToString()}", style = MaterialTheme.typography.bodySmall)
                    }
                    req.minimumCgpa?.let { Text("Min CGPA: $it", style = MaterialTheme.typography.bodySmall) }
                    if (req.requiredSkills.isNotEmpty()) {
                        Text("Skills: ${req.requiredSkills.joinToString()}", style = MaterialTheme.typography.bodySmall)
                    }
                    if (req.requiredDocuments.isNotEmpty()) {
                        Text("Documents: ${req.requiredDocuments.joinToString()}", style = MaterialTheme.typography.bodySmall)
                    }
                }
            }
        }

        item.sourceMessage?.let { src ->
            Card(modifier = Modifier.fillMaxWidth()) {
                Column(Modifier.padding(14.dp)) {
                    Text("Original Shared Content", fontWeight = FontWeight.SemiBold)
                    Spacer(Modifier.height(4.dp))
                    Text(src, style = MaterialTheme.typography.bodySmall)
                }
            }
        }

        if (!item.applicationUrl.isNullOrBlank()) {
            Button(
                onClick = {
                    val intent = Intent(Intent.ACTION_VIEW, Uri.parse(item.applicationUrl))
                    context.startActivity(intent)
                    showApplyConfirm = true
                },
                modifier = Modifier.fillMaxWidth()
            ) {
                Text("Apply Now (Open Link)")
            }
        }

        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            OutlinedButton(
                onClick = { showEditDialog = true },
                modifier = Modifier.weight(1f)
            ) { Text("Edit") }
            OutlinedButton(
                onClick = {
                    scope.launch {
                        api.recheckEligibility(item.id).body()?.let {
                            opp = item.copy(eligibilityResult = it)
                            feedback = "Eligibility recalculated."
                        }
                    }
                },
                modifier = Modifier.weight(1f)
            ) { Text("Recheck") }
        }

        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            OutlinedButton(
                onClick = {
                    scope.launch {
                        api.patchInboxOpportunity(item.id, InboxPatchRequest("Saved")).body()?.let { opp = it }
                    }
                },
                modifier = Modifier.weight(1f)
            ) { Text("Save") }
            OutlinedButton(
                onClick = { showApplyConfirm = true },
                modifier = Modifier.weight(1f)
            ) { Text("Mark Applied") }
            TextButton(
                onClick = {
                    scope.launch {
                        api.deleteInboxOpportunity(item.id)
                        onBack()
                    }
                }
            ) { Text("Delete", color = MaterialTheme.colorScheme.error) }
        }
    }
}
