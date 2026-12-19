package com.applymate.app.ui

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import com.applymate.app.data.*
import kotlinx.coroutines.launch

@Composable
fun ProfileScreen(api: ApiService) {
    val scope = rememberCoroutineScope()
    var usn by remember { mutableStateOf("") }
    var branch by remember { mutableStateOf("") }
    var cgpa by remember { mutableStateOf("") }
    var gradYear by remember { mutableStateOf("") }
    var backlogs by remember { mutableStateOf("") }
    var college by remember { mutableStateOf("") }
    var fullName by remember { mutableStateOf("") }
    var feedback by remember { mutableStateOf<String?>(null) }

    LaunchedEffect(Unit) {
        try {
            val prof = api.getProfile().body() ?: return@LaunchedEffect
            val personal = prof["personal"] as? Map<*, *>
            val academic = prof["academic"] as? Map<*, *>
            fullName = personal?.get("full_name")?.toString() ?: ""
            usn = academic?.get("usn")?.toString() ?: ""
            branch = academic?.get("branch")?.toString() ?: ""
            college = academic?.get("college_name")?.toString() ?: ""
            cgpa = academic?.get("cgpa")?.toString() ?: ""
            gradYear = academic?.get("graduation_year")?.toString()?.removeSuffix(".0") ?: ""
            backlogs = academic?.get("active_backlogs")?.toString()?.removeSuffix(".0") ?: ""
        } catch (_: Exception) {
        }
    }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .padding(16.dp)
            .verticalScroll(rememberScrollState()),
        verticalArrangement = Arrangement.spacedBy(10.dp)
    ) {
        Text("Student Profile", style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.Bold)
        feedback?.let { Text(it, color = MaterialTheme.colorScheme.primary, style = MaterialTheme.typography.bodySmall) }

        OutlinedTextField(fullName, { fullName = it }, label = { Text("Full Name") }, modifier = Modifier.fillMaxWidth())
        OutlinedTextField(college, { college = it }, label = { Text("College Name") }, modifier = Modifier.fillMaxWidth())
        OutlinedTextField(usn, { usn = it }, label = { Text("USN / Registration ID") }, modifier = Modifier.fillMaxWidth())
        OutlinedTextField(branch, { branch = it }, label = { Text("Branch / Department") }, modifier = Modifier.fillMaxWidth())
        OutlinedTextField(cgpa, { cgpa = it }, label = { Text("Current CGPA") }, modifier = Modifier.fillMaxWidth())
        OutlinedTextField(gradYear, { gradYear = it }, label = { Text("Graduation Year") }, modifier = Modifier.fillMaxWidth())
        OutlinedTextField(backlogs, { backlogs = it }, label = { Text("Active Backlogs") }, modifier = Modifier.fillMaxWidth())

        Button(
            onClick = {
                scope.launch {
                    val academicMap = mutableMapOf<String, Any>(
                        "college_name" to college,
                        "usn" to usn,
                        "branch" to branch
                    )
                    cgpa.toDoubleOrNull()?.let { academicMap["cgpa"] = it }
                    gradYear.toIntOrNull()?.let { academicMap["graduation_year"] = it }
                    backlogs.toIntOrNull()?.let { academicMap["active_backlogs"] = it }

                    val res = api.patchProfile(
                        mapOf(
                            "personal" to mapOf("full_name" to fullName),
                            "academic" to academicMap
                        )
                    )
                    feedback = if (res.isSuccessful) "Profile saved!" else "Failed to save profile."
                }
            },
            modifier = Modifier.fillMaxWidth()
        ) {
            Text("Save Profile")
        }
    }
}

@Composable
fun ApplicationsScreen(api: ApiService) {
    val scope = rememberCoroutineScope()
    var apps by remember { mutableStateOf<List<ApplicationDto>>(emptyList()) }
    var loading by remember { mutableStateOf(true) }

    fun load() {
        scope.launch {
            loading = true
            try {
                api.listApplications().body()?.let { apps = it }
            } finally {
                loading = false
            }
        }
    }

    LaunchedEffect(Unit) { load() }

    Column(Modifier.fillMaxSize().padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        Text("Application Tracker", style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.Bold)
        if (loading) {
            CircularProgressIndicator()
        } else if (apps.isEmpty()) {
            Text("No applications tracked yet.", style = MaterialTheme.typography.bodySmall)
        } else {
            LazyColumn(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                items(apps, key = { it.id }) { app ->
                    Card(Modifier.fillMaxWidth()) {
                        Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                            Text(app.companyName, fontWeight = FontWeight.Bold)
                            Text(app.jobTitle, style = MaterialTheme.typography.bodyMedium)
                            Text("Status: ${app.status}", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.primary)
                            app.deadline?.let { Text("Deadline: $it", style = MaterialTheme.typography.labelSmall) }
                            Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                                listOf("Applied", "Interview Scheduled", "Selected").forEach { nextStatus ->
                                    if (app.status != nextStatus) {
                                        TextButton(onClick = {
                                            scope.launch {
                                                api.updateApplication(app.id, ApplicationUpdateDto(nextStatus))
                                                load()
                                            }
                                        }) { Text(nextStatus, style = MaterialTheme.typography.labelSmall) }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}

@Composable
fun NotificationsScreen(api: ApiService) {
    val scope = rememberCoroutineScope()
    var notifs by remember { mutableStateOf<List<NotificationDto>>(emptyList()) }

    fun load() {
        scope.launch {
            api.listNotifications().body()?.let { notifs = it.items }
        }
    }

    LaunchedEffect(Unit) { load() }

    Column(Modifier.fillMaxSize().padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
        Text("Notifications", style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.Bold)
        if (notifs.isEmpty()) {
            Text("No notifications yet.", style = MaterialTheme.typography.bodySmall)
        } else {
            LazyColumn(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                items(notifs, key = { it.id }) { n ->
                    Card(Modifier.fillMaxWidth()) {
                        Column(Modifier.padding(12.dp)) {
                            Text(n.title, fontWeight = FontWeight.SemiBold)
                            Text(n.message, style = MaterialTheme.typography.bodySmall)
                            if (!n.isRead) {
                                TextButton(onClick = {
                                    scope.launch {
                                        api.markNotificationRead(n.id)
                                        load()
                                    }
                                }) { Text("Mark Read") }
                            }
                        }
                    }
                }
            }
        }
    }
}

@Composable
fun SettingsScreen(
    tokenStore: TokenStore,
    api: ApiService,
    onLoggedOut: () -> Unit
) {
    val scope = rememberCoroutineScope()
    var serverUrl by remember { mutableStateOf(tokenStore.getApiBaseUrl()) }
    var savedMsg by remember { mutableStateOf<String?>(null) }

    Column(Modifier.fillMaxSize().padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
        Text("Settings & Privacy", style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.Bold)
        Text("Signed in as: ${tokenStore.getUserEmail() ?: "Student"}", style = MaterialTheme.typography.bodyMedium)

        OutlinedTextField(
            value = serverUrl,
            onValueChange = { serverUrl = it },
            label = { Text("Backend API URL") },
            modifier = Modifier.fillMaxWidth()
        )
        Button(onClick = {
            savedMsg = if (tokenStore.setApiBaseUrl(serverUrl)) {
                "Server URL updated."
            } else {
                "Invalid URL. Release builds require a public HTTPS URL (no localhost or private LAN IP)."
            }
        }) { Text("Save Server URL") }

        savedMsg?.let { Text(it, color = MaterialTheme.colorScheme.primary, style = MaterialTheme.typography.bodySmall) }

        Card(Modifier.fillMaxWidth()) {
            Column(Modifier.padding(12.dp)) {
                Text("Privacy Guarantee", fontWeight = FontWeight.SemiBold)
                Text(
                    "ApplyMate never monitors WhatsApp or private chats. It only processes content you explicitly share via Android Share or paste manually.",
                    style = MaterialTheme.typography.bodySmall
                )
            }
        }

        OutlinedButton(
            onClick = {
                scope.launch {
                    try {
                        api.logout(mapOf("refresh_token" to tokenStore.getRefreshToken()))
                    } catch (_: Exception) {
                    }
                    tokenStore.clearSession()
                    onLoggedOut()
                }
            },
            modifier = Modifier.fillMaxWidth()
        ) {
            Text("Sign Out")
        }
    }
}
