from datetime import date
from typing import Optional
from sqlalchemy.orm import Session
from app.models import (
    User, PartyBranch, MemberApplication, ThoughtReport,
    OrganizationTransfer, UserRole, MemberStatus, ApplicationStage
)
from app.schemas import (
    MemberApplicationCreate, ThoughtReportCreate,
    OrganizationTransferCreate
)
from app.core.security import get_password_hash


def get_user_by_username(db: Session, username: str) -> Optional[User]:
    return db.query(User).filter(User.username == username).first()


def get_user_by_id(db: Session, user_id: int) -> Optional[User]:
    return db.query(User).filter(User.id == user_id).first()


def create_user(db: Session, user_data) -> User:
    hashed_password = get_password_hash(user_data.password)
    db_user = User(
        username=user_data.username,
        password_hash=hashed_password,
        real_name=user_data.real_name,
        phone=user_data.phone,
        email=user_data.email,
        role=UserRole.APPLICANT,
        status=MemberStatus.APPLICANT
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user


def update_user(db: Session, user_id: int, user_data) -> Optional[User]:
    db_user = get_user_by_id(db, user_id)
    if db_user:
        update_data = user_data.dict(exclude_unset=True)
        for key, value in update_data.items():
            setattr(db_user, key, value)
        db.commit()
        db.refresh(db_user)
    return db_user


def get_branch_by_id(db: Session, branch_id: int) -> Optional[PartyBranch]:
    return db.query(PartyBranch).filter(PartyBranch.id == branch_id).first()


def get_all_branches(db: Session, skip: int = 0, limit: int = 100):
    return db.query(PartyBranch).offset(skip).limit(limit).all()


def create_branch(db: Session, branch_data) -> PartyBranch:
    db_branch = PartyBranch(
        name=branch_data.name,
        description=branch_data.description
    )
    db.add(db_branch)
    db.commit()
    db.refresh(db_branch)
    return db_branch


def create_member_application(
    db: Session,
    applicant_id: int,
    application_data: MemberApplicationCreate
) -> MemberApplication:
    db_application = MemberApplication(
        applicant_id=applicant_id,
        stage=ApplicationStage.SUBMITTED,
        application_letter=application_data.application_letter,
        self_introduction=application_data.self_introduction,
        family_background=application_data.family_background
    )
    db.add(db_application)
    
    applicant = get_user_by_id(db, applicant_id)
    if applicant:
        applicant.status = MemberStatus.APPLICANT
    
    db.commit()
    db.refresh(db_application)
    return db_application


def get_application_by_id(db: Session, application_id: int) -> Optional[MemberApplication]:
    return db.query(MemberApplication).filter(MemberApplication.id == application_id).first()


def get_applications_by_user(db: Session, user_id: int):
    return db.query(MemberApplication).filter(
        MemberApplication.applicant_id == user_id
    ).order_by(MemberApplication.created_at.desc()).all()


def review_application_branch(
    db: Session,
    application_id: int,
    reviewer_id: int,
    comment: str,
    approved: bool
) -> Optional[MemberApplication]:
    application = get_application_by_id(db, application_id)
    if not application:
        return None
    
    application.branch_review_comment = comment
    application.branch_review_date = date.today()
    application.branch_reviewer_id = reviewer_id
    
    if approved:
        application.stage = ApplicationStage.BRANCH_REVIEW
    else:
        application.stage = ApplicationStage.SUBMITTED
    
    db.commit()
    db.refresh(application)
    return application


def approve_application_committee(
    db: Session,
    application_id: int,
    comment: str,
    approved: bool,
    branch_id: Optional[int] = None
) -> Optional[MemberApplication]:
    application = get_application_by_id(db, application_id)
    if not application:
        return None
    
    application.committee_approval_comment = comment
    application.committee_approval_date = date.today()
    
    if approved:
        application.stage = ApplicationStage.COMMITTEE_APPROVAL
        application.is_active_member = True
        application.active_member_date = date.today()
        
        applicant = get_user_by_id(db, application.applicant_id)
        if applicant:
            applicant.status = MemberStatus.ACTIVE_MEMBER
            applicant.role = UserRole.MEMBER
            applicant.join_date = date.today()
            if branch_id:
                applicant.branch_id = branch_id
    else:
        application.stage = ApplicationStage.BRANCH_REVIEW
    
    db.commit()
    db.refresh(application)
    return application


def convert_to_probationary(
    db: Session,
    application_id: int
) -> Optional[MemberApplication]:
    application = get_application_by_id(db, application_id)
    if not application:
        return None
    
    application.stage = ApplicationStage.PROBATIONARY
    application.is_probationary = True
    application.probation_start_date = date.today()
    
    applicant = get_user_by_id(db, application.applicant_id)
    if applicant:
        applicant.status = MemberStatus.PROBATIONARY
        applicant.probation_start_date = date.today()
    
    db.commit()
    db.refresh(application)
    return application


def convert_to_full_member(
    db: Session,
    application_id: int
) -> Optional[MemberApplication]:
    application = get_application_by_id(db, application_id)
    if not application:
        return None
    
    application.stage = ApplicationStage.FULL_MEMBER
    application.is_full_member = True
    application.full_member_date = date.today()
    
    applicant = get_user_by_id(db, application.applicant_id)
    if applicant:
        applicant.status = MemberStatus.ACTIVE_MEMBER
        applicant.full_member_date = date.today()
    
    db.commit()
    db.refresh(application)
    return application


def create_thought_report(
    db: Session,
    member_id: int,
    report_data: ThoughtReportCreate
) -> ThoughtReport:
    db_report = ThoughtReport(
        member_id=member_id,
        title=report_data.title,
        content=report_data.content,
        report_type=report_data.report_type
    )
    db.add(db_report)
    db.commit()
    db.refresh(db_report)
    return db_report


def get_thought_reports_by_user(db: Session, user_id: int):
    return db.query(ThoughtReport).filter(
        ThoughtReport.member_id == user_id
    ).order_by(ThoughtReport.submitted_at.desc()).all()


def review_thought_report(
    db: Session,
    report_id: int,
    reviewer_id: int,
    comment: str
) -> Optional[ThoughtReport]:
    report = db.query(ThoughtReport).filter(ThoughtReport.id == report_id).first()
    if not report:
        return None
    
    report.reviewed = True
    report.reviewer_id = reviewer_id
    report.review_comment = comment
    report.reviewed_at = date.today()
    
    db.commit()
    db.refresh(report)
    return report


def create_organization_transfer(
    db: Session,
    member_id: int,
    transfer_data: OrganizationTransferCreate
) -> Optional[OrganizationTransfer]:
    member = get_user_by_id(db, member_id)
    if not member or not member.branch_id:
        return None
    
    db_transfer = OrganizationTransfer(
        member_id=member_id,
        from_branch_id=member.branch_id,
        to_branch_id=transfer_data.to_branch_id,
        to_organization=transfer_data.to_organization,
        transfer_type=transfer_data.transfer_type,
        reason=transfer_data.reason,
        applicant_comment=transfer_data.applicant_comment,
        status="pending"
    )
    db.add(db_transfer)
    db.commit()
    db.refresh(db_transfer)
    return db_transfer


def get_transfer_by_id(db: Session, transfer_id: int) -> Optional[OrganizationTransfer]:
    return db.query(OrganizationTransfer).filter(OrganizationTransfer.id == transfer_id).first()


def approve_transfer_from_branch(
    db: Session,
    transfer_id: int,
    approver_id: int,
    comment: str,
    approved: bool
) -> Optional[OrganizationTransfer]:
    transfer = get_transfer_by_id(db, transfer_id)
    if not transfer:
        return None
    
    transfer.from_branch_approval = approved
    transfer.from_branch_comment = comment
    transfer.from_branch_approver_id = approver_id
    transfer.from_branch_approved_at = date.today()
    
    if approved:
        transfer.status = "from_approved"
    else:
        transfer.status = "rejected"
    
    db.commit()
    db.refresh(transfer)
    return transfer


def approve_transfer_to_branch(
    db: Session,
    transfer_id: int,
    approver_id: int,
    comment: str,
    approved: bool
) -> Optional[OrganizationTransfer]:
    transfer = get_transfer_by_id(db, transfer_id)
    if not transfer:
        return None
    
    transfer.to_branch_approval = approved
    transfer.to_branch_comment = comment
    transfer.to_branch_approver_id = approver_id
    transfer.to_branch_approved_at = date.today()
    
    if approved:
        transfer.status = "completed"
        transfer.transfer_date = date.today()
        
        member = get_user_by_id(db, transfer.member_id)
        if member:
            if transfer.to_branch_id:
                member.branch_id = transfer.to_branch_id
            else:
                member.status = MemberStatus.TRANSFERRED_OUT
                member.branch_id = None
    else:
        transfer.status = "rejected"
    
    db.commit()
    db.refresh(transfer)
    return transfer


def get_members_by_branch(db: Session, branch_id: int, skip: int = 0, limit: int = 100):
    return db.query(User).filter(
        User.branch_id == branch_id,
        User.status.in_([MemberStatus.ACTIVE_MEMBER, MemberStatus.PROBATIONARY])
    ).offset(skip).limit(limit).all()
