from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class PersonalInfo(BaseModel):
    full_name: Optional[str] = None
    first_name: Optional[str] = None
    middle_name: Optional[str] = None
    last_name: Optional[str] = None
    date_of_birth: Optional[str] = None
    gender: Optional[str] = None
    email: Optional[str] = None
    alternate_email: Optional[str] = None
    primary_mobile: Optional[str] = None
    alternate_mobile: Optional[str] = None
    current_address: Optional[str] = None
    permanent_address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    country: Optional[str] = None
    pin_code: Optional[str] = None


class AcademicInfo(BaseModel):
    usn: Optional[str] = None
    college_name: Optional[str] = None
    university_name: Optional[str] = None
    degree: Optional[str] = None
    course: Optional[str] = None
    branch: Optional[str] = None
    current_semester: Optional[int] = Field(default=None, ge=1, le=12)
    graduation_year: Optional[int] = Field(default=None, ge=1990, le=2040)
    cgpa: Optional[float] = Field(default=None, ge=0.0, le=10.0)
    percentage: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    active_backlogs: Optional[int] = Field(default=None, ge=0)
    history_of_backlogs: Optional[bool] = None


class TenthEducation(BaseModel):
    school_name: Optional[str] = None
    board: Optional[str] = None
    passing_year: Optional[int] = None
    percentage_or_cgpa: Optional[str] = None


class TwelfthEducation(BaseModel):
    institution_name: Optional[str] = None
    board: Optional[str] = None
    passing_year: Optional[int] = None
    percentage: Optional[float] = None
    stream: Optional[str] = None


class DegreeEducation(BaseModel):
    college: Optional[str] = None
    university: Optional[str] = None
    course: Optional[str] = None
    start_year: Optional[int] = None
    expected_graduation_year: Optional[int] = None
    semester_marks: Optional[List[Dict[str, Any]]] = None
    overall_cgpa: Optional[float] = None


class PreviousEducation(BaseModel):
    tenth: Optional[TenthEducation] = None
    twelfth: Optional[TwelfthEducation] = None
    degree: Optional[DegreeEducation] = None


class ExperienceItem(BaseModel):
    company: str
    role: str
    duration: Optional[str] = None
    description: Optional[str] = None


class ProfessionalInfo(BaseModel):
    technical_skills: List[str] = Field(default_factory=list)
    programming_languages: List[str] = Field(default_factory=list)
    frameworks: List[str] = Field(default_factory=list)
    databases: List[str] = Field(default_factory=list)
    tools: List[str] = Field(default_factory=list)
    soft_skills: List[str] = Field(default_factory=list)
    achievements: List[str] = Field(default_factory=list)
    publications: List[str] = Field(default_factory=list)
    internships: List[ExperienceItem] = Field(default_factory=list)
    work_experience: List[ExperienceItem] = Field(default_factory=list)


class OnlineProfiles(BaseModel):
    linkedin_url: Optional[str] = None
    github_url: Optional[str] = None
    portfolio_url: Optional[str] = None
    hackerrank_url: Optional[str] = None
    leetcode_url: Optional[str] = None
    other_links: List[Dict[str, str]] = Field(default_factory=list)


class PreferencesInfo(BaseModel):
    preferred_locations: List[str] = Field(default_factory=list)
    preferred_roles: List[str] = Field(default_factory=list)
    internship_preferences: Optional[str] = None
    availability: Optional[str] = None
    notice_period: Optional[str] = None
    willing_to_relocate: Optional[bool] = True


class ProfileUpdateRequest(BaseModel):
    personal: Optional[PersonalInfo] = None
    academic: Optional[AcademicInfo] = None
    previous_education: Optional[PreviousEducation] = None
    professional: Optional[ProfessionalInfo] = None
    online_profiles: Optional[OnlineProfiles] = None
    preferences: Optional[PreferencesInfo] = None


class AcademicRecordCreate(BaseModel):
    level: str = Field(..., min_length=2, max_length=60)  # e.g., 10th, 12th, Diploma, Degree, Semester
    institution_name: str = Field(..., min_length=2, max_length=200)
    board_or_university: Optional[str] = None
    stream_or_course: Optional[str] = None
    passing_year: Optional[int] = None
    score: Optional[str] = None  # CGPA or Percentage
    semester: Optional[int] = None
    notes: Optional[str] = None


class ProjectCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=150)
    description: Optional[str] = None
    tech_stack: List[str] = Field(default_factory=list)
    repo_url: Optional[str] = None
    live_url: Optional[str] = None
    duration: Optional[str] = None


class CertificationCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=150)
    issuer: str = Field(..., min_length=2, max_length=150)
    issue_date: Optional[str] = None
    credential_id: Optional[str] = None
    credential_url: Optional[str] = None


class ProfileCompletionResponse(BaseModel):
    completion_percentage: int
    completed_count: int
    total_count: int
    missing_fields: List[Dict[str, str]]
    section_scores: Dict[str, int]
    updated_at: Optional[datetime] = None
