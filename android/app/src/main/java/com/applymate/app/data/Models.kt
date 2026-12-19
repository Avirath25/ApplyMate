package com.applymate.app.data

import com.google.gson.annotations.SerializedName

data class LoginRequest(val email: String, val password: String)
data class RegisterRequest(
    @SerializedName("full_name") val fullName: String,
    val email: String,
    @SerializedName("mobile_number") val mobileNumber: String,
    val password: String,
    @SerializedName("college_name") val collegeName: String
)
data class RefreshRequest(@SerializedName("refresh_token") val refreshToken: String)

data class UserDto(
    val id: String,
    @SerializedName("full_name") val fullName: String,
    val email: String,
    @SerializedName("mobile_number") val mobileNumber: String? = null,
    @SerializedName("college_name") val collegeName: String? = null
)

data class TokenResponse(
    @SerializedName("access_token") val accessToken: String,
    @SerializedName("refresh_token") val refreshToken: String,
    val user: UserDto
)

data class CaptureMessageRequest(
    @SerializedName("message_text") val messageText: String,
    val source: String = "android_share"
)

data class CaptureResponse(
    @SerializedName("duplicate_message") val duplicateMessage: Boolean = false,
    @SerializedName("is_placement") val isPlacement: Boolean = false,
    @SerializedName("opportunities_created") val opportunitiesCreated: Int = 0,
    val opportunities: List<InboxOpportunityDto> = emptyList(),
    val message: String? = null
)

data class EligibilityCriterionDto(
    val criterion: String,
    val required: String? = null,
    @SerializedName("student_value") val studentValue: String? = null,
    val result: String,
    val explanation: String
)

data class EligibilityResultDto(
    val status: String,
    val summary: String? = null,
    val breakdown: List<EligibilityCriterionDto> = emptyList()
)

data class EligibilityRequirementsDto(
    @SerializedName("eligible_branches") val eligibleBranches: List<String> = emptyList(),
    @SerializedName("minimum_cgpa") val minimumCgpa: Double? = null,
    @SerializedName("active_backlogs_allowed") val activeBacklogsAllowed: Int? = null,
    @SerializedName("graduation_years") val graduationYears: List<Int> = emptyList(),
    @SerializedName("required_skills") val requiredSkills: List<String> = emptyList(),
    @SerializedName("required_documents") val requiredDocuments: List<String> = emptyList()
)

data class InboxOpportunityDto(
    val id: String,
    @SerializedName("company_name") val companyName: String,
    @SerializedName("job_title") val jobTitle: String,
    @SerializedName("job_description") val jobDescription: String? = null,
    @SerializedName("eligibility_requirements") val eligibilityRequirements: EligibilityRequirementsDto? = null,
    @SerializedName("application_url") val applicationUrl: String? = null,
    val deadline: String? = null,
    val salary: String? = null,
    val location: String? = null,
    val source: String? = null,
    @SerializedName("source_message") val sourceMessage: String? = null,
    @SerializedName("eligibility_result") val eligibilityResult: EligibilityResultDto? = null,
    val status: String = "New",
    @SerializedName("created_at") val createdAt: String? = null
)

data class InboxPatchRequest(val status: String)

data class InboxEditRequest(
    @SerializedName("company_name") val companyName: String? = null,
    @SerializedName("job_title") val jobTitle: String? = null,
    @SerializedName("minimum_cgpa") val minimumCgpa: Double? = null,
    val deadline: String? = null,
    val location: String? = null,
    val salary: String? = null
)

data class MarkAppliedRequest(val notes: String? = null)

data class ApplicationDto(
    val id: String,
    @SerializedName("company_name") val companyName: String,
    @SerializedName("job_title") val jobTitle: String,
    val status: String,
    val deadline: String? = null,
    @SerializedName("application_date") val applicationDate: String? = null,
    @SerializedName("application_url") val applicationUrl: String? = null,
    val notes: String? = null
)

data class ApplicationUpdateDto(val status: String)

data class AppStatsDto(
    @SerializedName("total_opportunities") val totalOpportunities: Int = 0,
    @SerializedName("total_applications") val totalApplications: Int = 0,
    @SerializedName("pending_applications") val pendingApplications: Int = 0,
    @SerializedName("interviews_scheduled") val interviewsScheduled: Int = 0,
    @SerializedName("selected_applications") val selectedApplications: Int = 0
)

data class ProfileCompletionDto(
    @SerializedName("completion_percentage") val completionPercentage: Int = 0
)

data class NotificationDto(
    val id: String,
    val title: String,
    val message: String,
    @SerializedName("is_read") val isRead: Boolean = false,
    @SerializedName("opportunity_id") val opportunityId: String? = null
)

data class NotificationsResponseDto(
    val items: List<NotificationDto> = emptyList(),
    @SerializedName("unread_count") val unreadCount: Int = 0
)

data class ResumeDto(
    val id: String,
    @SerializedName("original_filename") val originalFilename: String,
    val label: String,
    @SerializedName("is_default") val isDefault: Boolean = false
)
