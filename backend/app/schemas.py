from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, EmailStr, Field, HttpUrl

class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=2, max_length=160)

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class UserProfileUpdate(BaseModel):
    full_name: str | None = Field(default=None, max_length=160)
    college_name: str | None = Field(default=None, max_length=200)
    degree: str | None = Field(default=None, max_length=120)
    graduation_year: int | None = Field(default=None, ge=2000, le=2100)
    location: str | None = Field(default=None, max_length=160)
    skills: list[str] | None = None

class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    email: EmailStr
    full_name: str | None
    college_name: str | None
    degree: str | None
    graduation_year: int | None
    location: str | None
    skills: list[str]

class InternshipCreate(BaseModel):
    company_name: str = Field(min_length=1, max_length=200)
    title: str = Field(min_length=2, max_length=250)
    description: str | None = None
    location: str | None = None
    work_mode: Literal["remote", "hybrid", "onsite"] = "onsite"
    stipend_min: float | None = Field(default=None, ge=0)
    stipend_max: float | None = Field(default=None, ge=0)
    stipend_currency: str = Field(default="INR", min_length=3, max_length=3)
    duration: str | None = None
    application_url: HttpUrl
    source_name: str = "Manual"
    source_url: HttpUrl | None = None
    deadline: datetime | None = None

class InternshipResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    company_name: str
    title: str
    description: str | None
    location: str | None
    work_mode: str
    stipend_min: float | None
    stipend_max: float | None
    stipend_currency: str
    duration: str | None
    application_url: str
    source_name: str
    source_url: str | None
    is_active: bool
    posted_at: datetime | None
    deadline: datetime | None
    created_at: datetime

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse
