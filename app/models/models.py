from datetime import datetime, date
from sqlalchemy import Column, Integer, String, Text, DateTime, Date, ForeignKey, Float, Boolean, Enum as SQLEnum
from sqlalchemy.orm import relationship
from app.database import Base
import enum


class UserRole(str, enum.Enum):
    ADMIN = "admin"
    SECRETARY = "secretary"
    MEMBER = "member"
    APPLICANT = "applicant"


class MemberStatus(str, enum.Enum):
    APPLICANT = "applicant"
    ACTIVE_MEMBER = "active_member"
    PROBATIONARY = "probationary"
    TRANSFERRED_OUT = "transferred_out"


class ApplicationStage(str, enum.Enum):
    SUBMITTED = "submitted"
    BRANCH_REVIEW = "branch_review"
    COMMITTEE_APPROVAL = "committee_approval"
    ACTIVE_MEMBER = "active_member"
    PROBATIONARY = "probationary"
    FULL_MEMBER = "full_member"


class DuesStatus(str, enum.Enum):
    PENDING = "pending"
    PAID = "paid"
    OVERDUE = "overdue"


class AchievementStatus(str, enum.Enum):
    SUBMITTED = "submitted"
    REVIEWING = "reviewing"
    APPROVED = "approved"
    REJECTED = "rejected"


class ReservationStatus(str, enum.Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    CANCELLED = "cancelled"
    COMPLETED = "completed"


class NotificationType(str, enum.Enum):
    SYSTEM = "system"
    DUES = "dues"
    MEETING = "meeting"
    THOUGHT_REPORT = "thought_report"
    ACHIEVEMENT = "achievement"
    ROOM = "room"


class PartyBranch(Base):
    __tablename__ = "party_branches"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False, unique=True)
    description = Column(Text, nullable=True)
    secretary_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    members = relationship("User", back_populates="branch", foreign_keys="User.branch_id")
    secretary = relationship("User", foreign_keys=[secretary_id], back_populates="branch_as_secretary")
    rooms = relationship("MeetingRoom", back_populates="branch")
    achievements = relationship("Achievement", back_populates="branch")


class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    real_name = Column(String(50), nullable=False)
    id_card = Column(String(18), unique=True, nullable=True)
    phone = Column(String(20), nullable=True)
    email = Column(String(100), nullable=True)
    role = Column(SQLEnum(UserRole), default=UserRole.APPLICANT)
    status = Column(SQLEnum(MemberStatus), default=MemberStatus.APPLICANT)
    
    branch_id = Column(Integer, ForeignKey("party_branches.id"), nullable=True)
    join_date = Column(Date, nullable=True)
    probation_start_date = Column(Date, nullable=True)
    full_member_date = Column(Date, nullable=True)
    
    salary_base = Column(Float, default=0)
    is_active = Column(Boolean, default=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    branch = relationship("PartyBranch", back_populates="members", foreign_keys=[branch_id])
    branch_as_secretary = relationship("PartyBranch", back_populates="secretary", foreign_keys="PartyBranch.secretary_id")
    applications = relationship("MemberApplication", back_populates="applicant")
    thought_reports = relationship("ThoughtReport", back_populates="member")
    transfers = relationship("OrganizationTransfer", back_populates="member", foreign_keys="OrganizationTransfer.member_id")
    dues_records = relationship("DuesRecord", back_populates="member")
    dues_budgets = relationship("DuesBudget", back_populates="member")
    achievements = relationship("Achievement", back_populates="submitter")
    reservations = relationship("RoomReservation", back_populates="member")
    check_ins = relationship("CheckInRecord", back_populates="member")
    notifications = relationship("Notification", back_populates="user")
    todos = relationship("TodoItem", back_populates="user")


class MemberApplication(Base):
    __tablename__ = "member_applications"
    
    id = Column(Integer, primary_key=True, index=True)
    applicant_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    stage = Column(SQLEnum(ApplicationStage), default=ApplicationStage.SUBMITTED)
    
    application_letter = Column(Text, nullable=True)
    self_introduction = Column(Text, nullable=True)
    family_background = Column(Text, nullable=True)
    
    branch_review_comment = Column(Text, nullable=True)
    branch_review_date = Column(Date, nullable=True)
    branch_reviewer_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    
    committee_approval_comment = Column(Text, nullable=True)
    committee_approval_date = Column(Date, nullable=True)
    
    is_active_member = Column(Boolean, default=False)
    active_member_date = Column(Date, nullable=True)
    
    is_probationary = Column(Boolean, default=False)
    probation_start_date = Column(Date, nullable=True)
    
    is_full_member = Column(Boolean, default=False)
    full_member_date = Column(Date, nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    applicant = relationship("User", back_populates="applications", foreign_keys=[applicant_id])


class ThoughtReport(Base):
    __tablename__ = "thought_reports"
    
    id = Column(Integer, primary_key=True, index=True)
    member_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    title = Column(String(200), nullable=False)
    content = Column(Text, nullable=False)
    report_type = Column(String(50), default="quarterly")
    
    submitted_at = Column(DateTime, default=datetime.utcnow)
    reviewed = Column(Boolean, default=False)
    reviewer_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    review_comment = Column(Text, nullable=True)
    reviewed_at = Column(DateTime, nullable=True)
    
    member = relationship("User", back_populates="thought_reports")


class OrganizationTransfer(Base):
    __tablename__ = "organization_transfers"
    
    id = Column(Integer, primary_key=True, index=True)
    member_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    from_branch_id = Column(Integer, ForeignKey("party_branches.id"), nullable=False)
    to_branch_id = Column(Integer, ForeignKey("party_branches.id"), nullable=True)
    to_organization = Column(String(200), nullable=True)
    
    transfer_type = Column(String(50), default="internal")
    reason = Column(Text, nullable=True)
    
    status = Column(String(50), default="pending")
    
    applicant_comment = Column(Text, nullable=True)
    from_branch_approval = Column(Boolean, nullable=True)
    from_branch_comment = Column(Text, nullable=True)
    from_branch_approver_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    from_branch_approved_at = Column(DateTime, nullable=True)
    
    to_branch_approval = Column(Boolean, nullable=True)
    to_branch_comment = Column(Text, nullable=True)
    to_branch_approver_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    to_branch_approved_at = Column(DateTime, nullable=True)
    
    transfer_date = Column(Date, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    member = relationship("User", back_populates="transfers", foreign_keys=[member_id])


class DuesBudget(Base):
    __tablename__ = "dues_budgets"
    
    id = Column(Integer, primary_key=True, index=True)
    member_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    year = Column(Integer, nullable=False)
    month = Column(Integer, nullable=False)
    
    salary_base = Column(Float, nullable=False)
    monthly_amount = Column(Float, nullable=False)
    frozen_amount = Column(Float, default=0)
    paid_amount = Column(Float, default=0)
    remaining_amount = Column(Float, default=0)
    
    is_overdue = Column(Boolean, default=False)
    overdue_days = Column(Integer, default=0)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    member = relationship("User", back_populates="dues_budgets")
    __table_args__ = (
        {'sqlite_autoincrement': True},
    )


class DuesRecord(Base):
    __tablename__ = "dues_records"
    
    id = Column(Integer, primary_key=True, index=True)
    member_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    budget_id = Column(Integer, ForeignKey("dues_budgets.id"), nullable=True)
    
    year = Column(Integer, nullable=False)
    month = Column(Integer, nullable=False)
    amount = Column(Float, nullable=False)
    
    payment_method = Column(String(50), default="cash")
    payment_reference = Column(String(100), nullable=True)
    
    status = Column(SQLEnum(DuesStatus), default=DuesStatus.PENDING)
    paid_at = Column(DateTime, nullable=True)
    
    collector_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    remark = Column(Text, nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    member = relationship("User", back_populates="dues_records")


class Achievement(Base):
    __tablename__ = "achievements"
    
    id = Column(Integer, primary_key=True, index=True)
    submitter_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    branch_id = Column(Integer, ForeignKey("party_branches.id"), nullable=True)
    
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    achievement_type = Column(String(50), default="paper")
    
    content_hash = Column(String(64), nullable=True)
    content_text = Column(Text, nullable=True)
    
    plagiarism_score = Column(Float, nullable=True)
    plagiarism_report = Column(Text, nullable=True)
    
    status = Column(SQLEnum(AchievementStatus), default=AchievementStatus.SUBMITTED)
    
    reviewer_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    review_comment = Column(Text, nullable=True)
    reviewed_at = Column(DateTime, nullable=True)
    
    award_level = Column(String(50), nullable=True)
    award_date = Column(Date, nullable=True)
    certificate_url = Column(String(500), nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    submitter = relationship("User", back_populates="achievements")
    branch = relationship("PartyBranch", back_populates="achievements")


class PlagiarismCheck(Base):
    __tablename__ = "plagiarism_checks"
    
    id = Column(Integer, primary_key=True, index=True)
    achievement_id = Column(Integer, ForeignKey("achievements.id"), nullable=False)
    
    compared_achievement_id = Column(Integer, ForeignKey("achievements.id"), nullable=True)
    similarity_score = Column(Float, nullable=False)
    matched_content = Column(Text, nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)


class MeetingRoom(Base):
    __tablename__ = "meeting_rooms"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    branch_id = Column(Integer, ForeignKey("party_branches.id"), nullable=True)
    
    capacity = Column(Integer, default=20)
    location = Column(String(200), nullable=True)
    description = Column(Text, nullable=True)
    
    has_projector = Column(Boolean, default=False)
    has_whiteboard = Column(Boolean, default=False)
    has_microphone = Column(Boolean, default=False)
    
    is_active = Column(Boolean, default=True)
    
    access_level = Column(String(50), default="branch")
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    branch = relationship("PartyBranch", back_populates="rooms")
    reservations = relationship("RoomReservation", back_populates="room")


class RoomReservation(Base):
    __tablename__ = "room_reservations"
    
    id = Column(Integer, primary_key=True, index=True)
    room_id = Column(Integer, ForeignKey("meeting_rooms.id"), nullable=False)
    member_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    participant_count = Column(Integer, default=0)
    
    start_time = Column(DateTime, nullable=False)
    end_time = Column(DateTime, nullable=False)
    
    status = Column(SQLEnum(ReservationStatus), default=ReservationStatus.PENDING)
    
    reviewer_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    review_comment = Column(Text, nullable=True)
    reviewed_at = Column(DateTime, nullable=True)
    
    check_in_code = Column(String(20), nullable=True)
    qr_code_url = Column(String(500), nullable=True)
    
    actual_start_time = Column(DateTime, nullable=True)
    actual_end_time = Column(DateTime, nullable=True)
    actual_duration_minutes = Column(Integer, default=0)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    room = relationship("MeetingRoom", back_populates="reservations")
    member = relationship("User", back_populates="reservations")
    check_ins = relationship("CheckInRecord", back_populates="reservation")


class CheckInRecord(Base):
    __tablename__ = "check_in_records"
    
    id = Column(Integer, primary_key=True, index=True)
    reservation_id = Column(Integer, ForeignKey("room_reservations.id"), nullable=False)
    member_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    check_in_time = Column(DateTime, default=datetime.utcnow)
    check_out_time = Column(DateTime, nullable=True)
    duration_minutes = Column(Integer, default=0)
    
    check_in_method = Column(String(50), default="qr_code")
    location_verified = Column(Boolean, default=True)
    
    reservation = relationship("RoomReservation", back_populates="check_ins")
    member = relationship("User", back_populates="check_ins")


class Notification(Base):
    __tablename__ = "notifications"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    title = Column(String(200), nullable=False)
    content = Column(Text, nullable=True)
    notification_type = Column(SQLEnum(NotificationType), default=NotificationType.SYSTEM)
    
    is_read = Column(Boolean, default=False)
    read_at = Column(DateTime, nullable=True)
    
    related_type = Column(String(50), nullable=True)
    related_id = Column(Integer, nullable=True)
    
    is_email_sent = Column(Boolean, default=False)
    email_sent_at = Column(DateTime, nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    user = relationship("User", back_populates="notifications")


class TodoItem(Base):
    __tablename__ = "todo_items"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    todo_type = Column(String(50), default="general")
    
    due_date = Column(DateTime, nullable=True)
    priority = Column(Integer, default=1)
    
    is_completed = Column(Boolean, default=False)
    completed_at = Column(DateTime, nullable=True)
    
    related_type = Column(String(50), nullable=True)
    related_id = Column(Integer, nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    user = relationship("User", back_populates="todos")
