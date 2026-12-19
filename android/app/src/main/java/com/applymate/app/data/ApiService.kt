package com.applymate.app.data

import okhttp3.MultipartBody
import okhttp3.RequestBody
import retrofit2.Response
import retrofit2.http.*

interface ApiService {
    @POST("auth/login")
    suspend fun login(@Body body: LoginRequest): Response<TokenResponse>

    @POST("auth/register")
    suspend fun register(@Body body: RegisterRequest): Response<TokenResponse>

    @POST("auth/refresh")
    suspend fun refresh(@Body body: RefreshRequest): Response<TokenResponse>

    @POST("auth/logout")
    suspend fun logout(@Body body: Map<String, String?>): Response<Map<String, String>>

    @DELETE("auth/account")
    suspend fun deleteAccount(): Response<Map<String, String>>

    @GET("profile")
    suspend fun getProfile(): Response<Map<String, Any>>

    @PATCH("profile")
    suspend fun patchProfile(@Body body: Map<String, Any>): Response<Map<String, Any>>

    @GET("profile/completion")
    suspend fun getProfileCompletion(): Response<ProfileCompletionDto>

    @GET("resumes")
    suspend fun listResumes(): Response<List<ResumeDto>>

    @PATCH("resumes/{id}")
    suspend fun updateResume(@Path("id") id: String, @Body body: Map<String, Any>): Response<ResumeDto>

    @POST("placement-inbox/capture")
    suspend fun captureMessage(@Body body: CaptureMessageRequest): Response<CaptureResponse>

    @Multipart
    @POST("placement-inbox/capture-files")
    suspend fun captureFiles(
        @Part files: List<MultipartBody.Part>,
        @Part("notes_text") notesText: RequestBody,
        @Part("source") source: RequestBody
    ): Response<CaptureResponse>

    @GET("placement-inbox")
    suspend fun listInbox(
        @Query("eligibility") eligibility: String? = null,
        @Query("status") status: String? = null,
        @Query("search") search: String? = null
    ): Response<List<InboxOpportunityDto>>

    @GET("placement-inbox/{id}")
    suspend fun getInboxOpportunity(@Path("id") id: String): Response<InboxOpportunityDto>

    @PATCH("placement-inbox/{id}")
    suspend fun patchInboxOpportunity(
        @Path("id") id: String,
        @Body body: InboxPatchRequest
    ): Response<InboxOpportunityDto>

    @PATCH("placement-inbox/{id}/edit")
    suspend fun editInboxOpportunity(
        @Path("id") id: String,
        @Body body: InboxEditRequest
    ): Response<InboxOpportunityDto>

    @DELETE("placement-inbox/{id}")
    suspend fun deleteInboxOpportunity(@Path("id") id: String): Response<Map<String, String>>

    @POST("placement-inbox/{id}/eligibility")
    suspend fun recheckEligibility(@Path("id") id: String): Response<EligibilityResultDto>

    @POST("placement-inbox/{id}/mark-applied")
    suspend fun markApplied(
        @Path("id") id: String,
        @Body body: MarkAppliedRequest
    ): Response<Map<String, String>>

    @GET("applications")
    suspend fun listApplications(): Response<List<ApplicationDto>>

    @GET("applications/stats")
    suspend fun getApplicationStats(): Response<AppStatsDto>

    @PATCH("applications/{id}")
    suspend fun updateApplication(
        @Path("id") id: String,
        @Body body: ApplicationUpdateDto
    ): Response<ApplicationDto>

    @GET("notifications")
    suspend fun listNotifications(): Response<NotificationsResponseDto>

    @PATCH("notifications/{id}/read")
    suspend fun markNotificationRead(@Path("id") id: String): Response<NotificationDto>
}
