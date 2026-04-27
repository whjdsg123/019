from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User, UserRole, PartyBranch
from app.schemas import (
    PartyBranchCreate, PartyBranchResponse,
    MemberApplicationCreate, MemberApplicationResponse,
    ThoughtReportCreate, ThoughtReportResponse,
    OrganizationTransferCreate, OrganizationTransferResponse,
    UserResponse
)
from app.core.security import get_current_active_user, require_role, is_secretary, is_admin
from app.services import (
    get_branch_by_id, get_all_branches, create_branch,
    create_member_application, get_application_by_id, get_applications_by_user,
    review_application_branch, approve_application_committee,
    convert_to_probationary, convert_to_full_member,
    create_thought_report, get_thought_reports_by_user, review_thought_report,
    create_organization_transfer, get_transfer_by_id,
    approve_transfer_from_branch, approve_transfer_to_branch,
    get_members_by_branch
)

router = APIRouter()


@router.post("/branches", response_model=PartyBranchResponse)
def create_new_branch(
    branch_data: PartyBranchCreate,
    current_user: User = Depends(require_role([UserRole.ADMIN])),
    db: Session = Depends(get_db)
):
    return create_branch(db, branch_data)


@router.get("/branches", response_model=list[PartyBranchResponse])
def list_branches(
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    return get_all_branches(db, skip, limit)


@router.get("/branches/{branch_id}", response_model=PartyBranchResponse)
def get_branch(
    branch_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    branch = get_branch_by_id(db, branch_id)
    if not branch:
        raise HTTPException(status_code=404, detail="党支部不存在")
    return branch


@router.get("/branches/{branch_id}/members", response_model=list[UserResponse])
def list_branch_members(
    branch_id: int,
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(require_role([UserRole.ADMIN, UserRole.SECRETARY])),
    db: Session = Depends(get_db)
):
    return get_members_by_branch(db, branch_id, skip, limit)


@router.post("/applications", response_model=MemberApplicationResponse)
def submit_application(
    application_data: MemberApplicationCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    return create_member_application(db, current_user.id, application_data)


@router.get("/applications/my", response_model=list[MemberApplicationResponse])
def get_my_applications(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    return get_applications_by_user(db, current_user.id)


@router.get("/applications/{application_id}", response_model=MemberApplicationResponse)
def get_application(
    application_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    application = get_application_by_id(db, application_id)
    if not application:
        raise HTTPException(status_code=404, detail="申请不存在")
    
    if application.applicant_id != current_user.id and not is_secretary(current_user):
        raise HTTPException(status_code=403, detail="权限不足")
    
    return application


@router.post("/applications/{application_id}/branch-review", response_model=MemberApplicationResponse)
def branch_review_application(
    application_id: int,
    review_data: dict,
    current_user: User = Depends(require_role([UserRole.SECRETARY])),
    db: Session = Depends(get_db)
):
    comment = review_data.get("comment", "")
    approved = review_data.get("approved", False)
    
    application = review_application_branch(
        db, application_id, current_user.id, comment, approved
    )
    
    if not application:
        raise HTTPException(status_code=404, detail="申请不存在")
    
    return application


@router.post("/applications/{application_id}/committee-approve", response_model=MemberApplicationResponse)
def committee_approve_application(
    application_id: int,
    review_data: dict,
    current_user: User = Depends(require_role([UserRole.ADMIN])),
    db: Session = Depends(get_db)
):
    comment = review_data.get("comment", "")
    approved = review_data.get("approved", False)
    branch_id = review_data.get("branch_id")
    
    application = approve_application_committee(
        db, application_id, comment, approved, branch_id
    )
    
    if not application:
        raise HTTPException(status_code=404, detail="申请不存在")
    
    return application


@router.post("/applications/{application_id}/probationary", response_model=MemberApplicationResponse)
def make_probationary(
    application_id: int,
    current_user: User = Depends(require_role([UserRole.ADMIN, UserRole.SECRETARY])),
    db: Session = Depends(get_db)
):
    application = convert_to_probationary(db, application_id)
    if not application:
        raise HTTPException(status_code=404, detail="申请不存在")
    return application


@router.post("/applications/{application_id}/full-member", response_model=MemberApplicationResponse)
def make_full_member(
    application_id: int,
    current_user: User = Depends(require_role([UserRole.ADMIN, UserRole.SECRETARY])),
    db: Session = Depends(get_db)
):
    application = convert_to_full_member(db, application_id)
    if not application:
        raise HTTPException(status_code=404, detail="申请不存在")
    return application


@router.post("/thought-reports", response_model=ThoughtReportResponse)
def submit_thought_report(
    report_data: ThoughtReportCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    return create_thought_report(db, current_user.id, report_data)


@router.get("/thought-reports/my", response_model=list[ThoughtReportResponse])
def get_my_thought_reports(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    return get_thought_reports_by_user(db, current_user.id)


@router.post("/thought-reports/{report_id}/review", response_model=ThoughtReportResponse)
def review_report(
    report_id: int,
    review_data: dict,
    current_user: User = Depends(require_role([UserRole.SECRETARY])),
    db: Session = Depends(get_db)
):
    comment = review_data.get("comment", "")
    
    report = review_thought_report(db, report_id, current_user.id, comment)
    if not report:
        raise HTTPException(status_code=404, detail="思想汇报不存在")
    
    return report


@router.post("/transfers", response_model=OrganizationTransferResponse)
def submit_transfer_request(
    transfer_data: OrganizationTransferCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    transfer = create_organization_transfer(db, current_user.id, transfer_data)
    if not transfer:
        raise HTTPException(status_code=400, detail="无法创建转接申请")
    return transfer


@router.get("/transfers/{transfer_id}", response_model=OrganizationTransferResponse)
def get_transfer(
    transfer_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    transfer = get_transfer_by_id(db, transfer_id)
    if not transfer:
        raise HTTPException(status_code=404, detail="转接申请不存在")
    
    if transfer.member_id != current_user.id and not is_secretary(current_user):
        raise HTTPException(status_code=403, detail="权限不足")
    
    return transfer


@router.post("/transfers/{transfer_id}/from-branch-approve", response_model=OrganizationTransferResponse)
def approve_from_branch(
    transfer_id: int,
    review_data: dict,
    current_user: User = Depends(require_role([UserRole.SECRETARY])),
    db: Session = Depends(get_db)
):
    comment = review_data.get("comment", "")
    approved = review_data.get("approved", False)
    
    transfer = approve_transfer_from_branch(
        db, transfer_id, current_user.id, comment, approved
    )
    
    if not transfer:
        raise HTTPException(status_code=404, detail="转接申请不存在")
    
    return transfer


@router.post("/transfers/{transfer_id}/to-branch-approve", response_model=OrganizationTransferResponse)
def approve_to_branch(
    transfer_id: int,
    review_data: dict,
    current_user: User = Depends(require_role([UserRole.SECRETARY])),
    db: Session = Depends(get_db)
):
    comment = review_data.get("comment", "")
    approved = review_data.get("approved", False)
    
    transfer = approve_transfer_to_branch(
        db, transfer_id, current_user.id, comment, approved
    )
    
    if not transfer:
        raise HTTPException(status_code=404, detail="转接申请不存在")
    
    return transfer
