from datetime import datetime, date
from typing import Optional, List
from pydantic import BaseModel, EmailStr
from app.models.models import (
    UserRole, MemberStatus, ApplicationStage, DuesStatus,
    AchievementStatus, ReservationStatus, NotificationType
)


class Token(BaseModel):
    access_token: str
    token_type: str


class TokenData(BaseModel):
    user_id: Optional[int] = None
    username: Optional[str] = None
    role: Optional[str] = None


class UserLogin(BaseModel):
    username: str
    password: str


class UserCreate(BaseModel):
    username: str
    password: str
    real_name: str
    phone: Optional[str] = None
    email: Optional[EmailStr] = None


class UserUpdate(BaseModel):
    real_name: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[EmailStr] = None
    salary_base: Optional[float] = None


class UserResponse(BaseModel):
    id: int
    username: str
    real_name: str
    phone: Optional[str]
    email: Optional[str]
    role: UserRole
    status: MemberStatus
    branch_id: Optional[int]
    join_date: Optional[date]
    salary_base: float
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


class PartyBranchCreate(BaseModel):
    name: str
    description: Optional[str] = None


class PartyBranchResponse(BaseModel):
    id: int
    name: str
    description: Optional[str]
    secretary_id: Optional[int]
    created_at: datetime

    class Config:
        from_attributes = True


class MemberApplicationCreate(BaseModel):
    application_letter: str
    self_introduction: str
    family_background: Optional[str] = None


class MemberApplicationResponse(BaseModel):
    id: int
    applicant_id: int
    stage: ApplicationStage
    application_letter: Optional[str]
    self_introduction: Optional[str]
    branch_review_comment: Optional[str]
    branch_review_date: Optional[date]
    is_active_member: bool
    is_probationary: bool
    is_full_member: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ThoughtReportCreate(BaseModel):
    title: str
    content: str
    report_type: str = "quarterly"


class ThoughtReportResponse(BaseModel):
    id: int
    member_id: int
    title: str
    content: str
    report_type: str
    submitted_at: datetime
    reviewed: bool
    review_comment: Optional[str]

    class Config:
        from_attributes = True


class OrganizationTransferCreate(BaseModel):
    to_branch_id: Optional[int] = None
    to_organization: Optional[str] = None
    transfer_type: str = "internal"
    reason: str
    applicant_comment: Optional[str] = None


class OrganizationTransferResponse(BaseModel):
    id: int
    member_id: int
    from_branch_id: int
    to_branch_id: Optional[int]
    to_organization: Optional[str]
    transfer_type: str
    reason: Optional[str]
    status: str
    created_at: datetime

    class Config:
        from_attributes = True


class DuesBudgetResponse(BaseModel):
    id: int
    member_id: int
    year: int
    month: int
    salary_base: float
    monthly_amount: float
    frozen_amount: float
    paid_amount: float
    remaining_amount: float
    is_overdue: bool
    overdue_days: int

    class Config:
        from_attributes = True


class DuesPaymentCreate(BaseModel):
    year: int
    month: int
    amount: float
    payment_method: str = "cash"
    payment_reference: Optional[str] = None


class DuesRecordResponse(BaseModel):
    id: int
    member_id: int
    budget_id: Optional[int]
    year: int
    month: int
    amount: float
    payment_method: str
    status: DuesStatus
    paid_at: Optional[datetime]

    class Config:
        from_attributes = True


class AchievementCreate(BaseModel):
    title: str
    description: Optional[str] = None
    achievement_type: str = "paper"
    content_text: Optional[str] = None
    award_level: Optional[str] = None
    award_date: Optional[date] = None
    certificate_url: Optional[str] = None


class AchievementResponse(BaseModel):
    id: int
    submitter_id: int
    branch_id: Optional[int]
    title: str
    description: Optional[str]
    achievement_type: str
    plagiarism_score: Optional[float]
    status: AchievementStatus
    review_comment: Optional[str]
    award_level: Optional[str]
    award_date: Optional[date]
    created_at: datetime

    class Config:
        from_attributes = True


class MeetingRoomCreate(BaseModel):
    name: str
    branch_id: Optional[int] = None
    capacity: int = 20
    location: Optional[str] = None
    description: Optional[str] = None
    has_projector: bool = False
    has_whiteboard: bool = False
    has_microphone: bool = False
    access_level: str = "branch"


class MeetingRoomResponse(BaseModel):
    id: int
    name: str
    branch_id: Optional[int]
    capacity: int
    location: Optional[str]
    description: Optional[str]
    has_projector: bool
    has_whiteboard: bool
    has_microphone: bool
    is_active: bool
    access_level: str

    class Config:
        from_attributes = True


class RoomReservationCreate(BaseModel):
    room_id: int
    title: str
    description: Optional[str] = None
    participant_count: int = 0
    start_time: datetime
    end_time: datetime


class RoomReservationResponse(BaseModel):
    id: int
    room_id: int
    member_id: int
    title: str
    description: Optional[str]
    participant_count: int
    start_time: datetime
    end_time: datetime
    status: ReservationStatus
    check_in_code: Optional[str]
    qr_code_url: Optional[str]
    actual_start_time: Optional[datetime]
    actual_end_time: Optional[datetime]
    actual_duration_minutes: int

    class Config:
        from_attributes = True


class CheckInResponse(BaseModel):
    id: int
    reservation_id: int
    member_id: int
    check_in_time: datetime
    check_out_time: Optional[datetime]
    duration_minutes: int
    check_in_method: str

    class Config:
        from_attributes = True


class NotificationResponse(BaseModel):
    id: int
    user_id: int
    title: str
    content: Optional[str]
    notification_type: NotificationType
    is_read: bool
    read_at: Optional[datetime]
    related_type: Optional[str]
    related_id: Optional[int]
    created_at: datetime

    class Config:
        from_attributes = True


class TodoItemCreate(BaseModel):
    title: str
    description: Optional[str] = None
    todo_type: str = "general"
    due_date: Optional[datetime] = None
    priority: int = 1


class TodoItemResponse(BaseModel):
    id: int
    user_id: int
    title: str
    description: Optional[str]
    todo_type: str
    due_date: Optional[datetime]
    priority: int
    is_completed: bool
    completed_at: Optional[datetime]
    created_at: datetime

    class Config:
        from_attributes = True
