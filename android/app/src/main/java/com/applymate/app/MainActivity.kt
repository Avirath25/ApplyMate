package com.applymate.app

import android.Manifest
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Build
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.padding
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.core.content.ContextCompat
import androidx.lifecycle.lifecycleScope
import com.applymate.app.data.RetrofitClient
import com.applymate.app.data.TokenStore
import com.applymate.app.share.ShareParser
import com.applymate.app.share.SharePayload
import com.applymate.app.ui.*
import kotlinx.coroutines.launch

class MainActivity : ComponentActivity() {
    private val pendingShare = mutableStateOf<SharePayload?>(null)

    private val notifPermissionLauncher = registerForActivityResult(
        ActivityResultContracts.RequestPermission()
    ) { /* Optional runtime notification permission */ }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        handleIncomingShare(intent)

        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            if (ContextCompat.checkSelfPermission(this, Manifest.permission.POST_NOTIFICATIONS)
                != PackageManager.PERMISSION_GRANTED
            ) {
                notifPermissionLauncher.launch(Manifest.permission.POST_NOTIFICATIONS)
            }
        }

        val tokenStore = TokenStore(applicationContext)

        setContent {
            MaterialTheme {
                ApplyMateAppRoot(
                    tokenStore = tokenStore,
                    incomingShare = pendingShare.value,
                    onConsumeShare = { pendingShare.value = null },
                    onSetShare = { pendingShare.value = it }
                )
            }
        }
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        setIntent(intent)
        handleIncomingShare(intent)
    }

    private fun handleIncomingShare(intent: Intent?) {
        lifecycleScope.launch {
            val parsed = ShareParser.parseIntent(applicationContext, intent)
            if (parsed != null) {
                pendingShare.value = parsed
            }
        }
    }
}

@Composable
fun ApplyMateAppRoot(
    tokenStore: TokenStore,
    incomingShare: SharePayload?,
    onConsumeShare: () -> Unit,
    onSetShare: (SharePayload) -> Unit
) {
    var loggedIn by remember { mutableStateOf(tokenStore.isLoggedIn() && tokenStore.hasValidServerUrl()) }
    var showRegister by remember { mutableStateOf(false) }
    var currentTab by remember { mutableStateOf("dashboard") }
    var selectedOpportunityId by remember { mutableStateOf<String?>(null) }

    val hasValidServer = tokenStore.hasValidServerUrl()
    val api = remember(loggedIn, hasValidServer, tokenStore.getApiBaseUrl()) {
        if (loggedIn && hasValidServer) RetrofitClient.create(tokenStore) else null
    }

    if (!loggedIn || api == null) {
        if (showRegister) {
            RegisterScreen(
                tokenStore = tokenStore,
                onRegisterSuccess = { loggedIn = true },
                onNavigateLogin = { showRegister = false }
            )
        } else {
            LoginScreen(
                tokenStore = tokenStore,
                onLoginSuccess = { loggedIn = true },
                onNavigateRegister = { showRegister = true }
            )
        }
        return
    }

    // If launched or resumed via Android Share Intent, show Share Capture Preview first
    if (incomingShare != null) {
        SharePreviewScreen(
            payload = incomingShare,
            api = api,
            onAnalysisComplete = { oppId ->
                onConsumeShare()
                if (oppId != null) {
                    selectedOpportunityId = oppId
                } else {
                    currentTab = "inbox"
                }
            },
            onAddMoreContent = {
                onConsumeShare()
                currentTab = "capture"
            },
            onCancel = { onConsumeShare() }
        )
        return
    }

    selectedOpportunityId?.let { oppId ->
        OpportunityDetailScreen(
            opportunityId = oppId,
            api = api,
            onBack = { selectedOpportunityId = null },
            onMarkedApplied = {
                selectedOpportunityId = null
                currentTab = "applications"
            }
        )
        return
    }

    Scaffold(
        bottomBar = {
            NavigationBar {
                NavigationBarItem(
                    selected = currentTab == "dashboard",
                    onClick = { currentTab = "dashboard" },
                    icon = { Icon(Icons.Default.Home, contentDescription = "Dashboard") },
                    label = { Text("Home") }
                )
                NavigationBarItem(
                    selected = currentTab == "inbox",
                    onClick = { currentTab = "inbox" },
                    icon = { Icon(Icons.Default.Inbox, contentDescription = "Inbox") },
                    label = { Text("Inbox") }
                )
                NavigationBarItem(
                    selected = currentTab == "capture",
                    onClick = { currentTab = "capture" },
                    icon = { Icon(Icons.Default.AddCircle, contentDescription = "Capture") },
                    label = { Text("Capture") }
                )
                NavigationBarItem(
                    selected = currentTab == "applications",
                    onClick = { currentTab = "applications" },
                    icon = { Icon(Icons.Default.Work, contentDescription = "Tracker") },
                    label = { Text("Tracker") }
                )
                NavigationBarItem(
                    selected = currentTab == "more",
                    onClick = { currentTab = "more" },
                    icon = { Icon(Icons.Default.Person, contentDescription = "Profile") },
                    label = { Text("Profile") }
                )
            }
        }
    ) { innerPadding ->
        Surface(modifier = Modifier.padding(innerPadding)) {
            when (currentTab) {
                "dashboard" -> DashboardScreen(
                    api = api,
                    userName = tokenStore.getUserName() ?: "Student",
                    onOpenInbox = { currentTab = "inbox" },
                    onOpenCapture = { currentTab = "capture" },
                    onOpenOpportunity = { selectedOpportunityId = it }
                )
                "inbox" -> InboxScreen(
                    api = api,
                    onOpenOpportunity = { selectedOpportunityId = it },
                    onOpenCapture = { currentTab = "capture" }
                )
                "capture" -> CaptureScreen(onPayloadReady = { onSetShare(it) })
                "applications" -> ApplicationsScreen(api = api)
                "more" -> ProfileAndMoreHub(
                    api = api,
                    tokenStore = tokenStore,
                    onLoggedOut = { loggedIn = false }
                )
            }
        }
    }
}

@Composable
fun ProfileAndMoreHub(
    api: com.applymate.app.data.ApiService,
    tokenStore: TokenStore,
    onLoggedOut: () -> Unit
) {
    var subTab by remember { mutableStateOf("profile") }
    Column {
        TabRow(selectedTabIndex = when (subTab) { "profile" -> 0; "notifications" -> 1; else -> 2 }) {
            Tab(selected = subTab == "profile", onClick = { subTab = "profile" }, text = { Text("Profile") })
            Tab(selected = subTab == "notifications", onClick = { subTab = "notifications" }, text = { Text("Alerts") })
            Tab(selected = subTab == "settings", onClick = { subTab = "settings" }, text = { Text("Settings") })
        }
        when (subTab) {
            "profile" -> ProfileScreen(api = api)
            "notifications" -> NotificationsScreen(api = api)
            else -> SettingsScreen(tokenStore = tokenStore, api = api, onLoggedOut = onLoggedOut)
        }
    }
}
