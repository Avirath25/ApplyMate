package com.applymate.app.ui

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.unit.dp
import com.applymate.app.data.*
import kotlinx.coroutines.launch

@Composable
fun LoginScreen(
    tokenStore: TokenStore,
    onLoginSuccess: () -> Unit,
    onNavigateRegister: () -> Unit
) {
    val scope = rememberCoroutineScope()
    var email by remember { mutableStateOf("") }
    var password by remember { mutableStateOf("") }
    var apiUrl by remember { mutableStateOf(tokenStore.getApiBaseUrl()) }
    var showServerConfig by remember { mutableStateOf(!tokenStore.hasValidServerUrl()) }
    var error by remember {
        mutableStateOf(
            if (!tokenStore.hasValidServerUrl()) {
                "Production HTTPS backend URL is not configured yet. Enter your deployed ApplyMate API URL (e.g., https://your-domain/api/) below."
            } else {
                null
            }
        )
    }
    var loading by remember { mutableStateOf(false) }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .padding(24.dp)
            .verticalScroll(rememberScrollState()),
        verticalArrangement = Arrangement.Center,
        horizontalAlignment = Alignment.CenterHorizontally
    ) {
        Text("ApplyMate", style = MaterialTheme.typography.headlineLarge, fontWeight = FontWeight.Bold)
        Text(
            "Share to ApplyMate. Analyze instantly. Apply smarter.",
            style = MaterialTheme.typography.bodySmall,
            color = MaterialTheme.colorScheme.onSurfaceVariant
        )
        Spacer(Modifier.height(24.dp))

        error?.let {
            Text(it, color = MaterialTheme.colorScheme.error, style = MaterialTheme.typography.bodySmall)
            Spacer(Modifier.height(8.dp))
        }

        OutlinedTextField(
            value = email,
            onValueChange = { email = it },
            label = { Text("Email") },
            singleLine = true,
            modifier = Modifier.fillMaxWidth()
        )
        Spacer(Modifier.height(10.dp))
        OutlinedTextField(
            value = password,
            onValueChange = { password = it },
            label = { Text("Password") },
            visualTransformation = PasswordVisualTransformation(),
            singleLine = true,
            modifier = Modifier.fillMaxWidth()
        )
        Spacer(Modifier.height(16.dp))

        Button(
            onClick = {
                scope.launch {
                    loading = true
                    error = null
                    try {
                        if (!tokenStore.setApiBaseUrl(apiUrl)) {
                            error = "Please enter a valid public HTTPS backend URL ending with /api/ (no localhost or private IP in release)."
                            showServerConfig = true
                            return@launch
                        }
                        val api = RetrofitClient.create(tokenStore)
                        val resp = api.login(LoginRequest(email.trim(), password))
                        if (resp.isSuccessful && resp.body() != null) {
                            val body = resp.body()!!
                            tokenStore.saveSession(
                                body.accessToken,
                                body.refreshToken,
                                body.user.email,
                                body.user.fullName
                            )
                            onLoginSuccess()
                        } else {
                            val errBody = resp.errorBody()?.string().orEmpty()
                            error = when (resp.code()) {
                                404 -> "Account has not been created for this email. Please create an account first."
                                401 -> "Incorrect password. Please try again."
                                else -> errBody.ifBlank { "Sign in failed (code ${resp.code()})." }
                            }
                        }
                    } catch (e: Exception) {
                        error = "Cannot reach server. Check internet or Backend URL."
                    } finally {
                        loading = false
                    }
                }
            },
            enabled = !loading,
            modifier = Modifier.fillMaxWidth()
        ) {
            Text(if (loading) "Signing in..." else "Sign In")
        }

        TextButton(onClick = onNavigateRegister) {
            Text("New student? Create an account")
        }

        TextButton(onClick = { showServerConfig = !showServerConfig }) {
            Text(if (showServerConfig) "Hide Server URL" else "Configure Backend URL")
        }

        if (showServerConfig) {
            OutlinedTextField(
                value = apiUrl,
                onValueChange = { apiUrl = it },
                label = { Text("Backend API URL") },
                singleLine = true,
                modifier = Modifier.fillMaxWidth()
            )
        }
    }
}

@Composable
fun RegisterScreen(
    tokenStore: TokenStore,
    onRegisterSuccess: () -> Unit,
    onNavigateLogin: () -> Unit
) {
    val scope = rememberCoroutineScope()
    var fullName by remember { mutableStateOf("") }
    var email by remember { mutableStateOf("") }
    var mobile by remember { mutableStateOf("") }
    var college by remember { mutableStateOf("") }
    var password by remember { mutableStateOf("") }
    var error by remember { mutableStateOf<String?>(null) }
    var loading by remember { mutableStateOf(false) }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .padding(24.dp)
            .verticalScroll(rememberScrollState()),
        verticalArrangement = Arrangement.Center
    ) {
        Text("Create Student Account", style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.Bold)
        Spacer(Modifier.height(16.dp))

        error?.let {
            Text(it, color = MaterialTheme.colorScheme.error, style = MaterialTheme.typography.bodySmall)
            Spacer(Modifier.height(8.dp))
        }

        OutlinedTextField(fullName, { fullName = it }, label = { Text("Full Name") }, modifier = Modifier.fillMaxWidth())
        Spacer(Modifier.height(8.dp))
        OutlinedTextField(email, { email = it }, label = { Text("Email") }, modifier = Modifier.fillMaxWidth())
        Spacer(Modifier.height(8.dp))
        OutlinedTextField(mobile, { mobile = it }, label = { Text("Mobile Number") }, modifier = Modifier.fillMaxWidth())
        Spacer(Modifier.height(8.dp))
        OutlinedTextField(college, { college = it }, label = { Text("College Name") }, modifier = Modifier.fillMaxWidth())
        Spacer(Modifier.height(8.dp))
        OutlinedTextField(
            password,
            { password = it },
            label = { Text("Password (min 8 chars)") },
            visualTransformation = PasswordVisualTransformation(),
            modifier = Modifier.fillMaxWidth()
        )
        Spacer(Modifier.height(16.dp))

        Button(
            onClick = {
                scope.launch {
                    if (password.length < 8) {
                        error = "Password must be at least 8 characters."
                        return@launch
                    }
                    loading = true
                    error = null
                    try {
                        if (!tokenStore.hasValidServerUrl()) {
                            error = "Production HTTPS backend URL is not configured. Go back to Sign In and configure it first."
                            return@launch
                        }
                        val api = RetrofitClient.create(tokenStore)
                        val resp = api.register(RegisterRequest(fullName, email.trim(), mobile, password, college))
                        if (resp.isSuccessful && resp.body() != null) {
                            val body = resp.body()!!
                            tokenStore.saveSession(
                                body.accessToken,
                                body.refreshToken,
                                body.user.email,
                                body.user.fullName
                            )
                            onRegisterSuccess()
                        } else {
                            error = when (resp.code()) {
                                409 -> "An account with this email already exists. Please sign in."
                                422 -> "Please check your email, mobile number, and password (min 8 chars)."
                                else -> "Registration failed (code ${resp.code()})."
                            }
                        }
                    } catch (e: Exception) {
                        error = "Network error while registering."
                    } finally {
                        loading = false
                    }
                }
            },
            enabled = !loading,
            modifier = Modifier.fillMaxWidth()
        ) {
            Text(if (loading) "Creating..." else "Create Account")
        }
        TextButton(onClick = onNavigateLogin) {
            Text("Already have an account? Sign In")
        }
    }
}
