from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User, UserRole
from app.schemas import AchievementCreate, AchievementResponse
from app.core.security import get_current_active_user, require_role, is_secretary
from app.services import (
    create_achievement, run_plagiarism_check,
    get_achievement_by_id, get_achievements_by_user, get_achievements_by_branch,
    get_pending_achievements, review_achievement, get_approved_achievements,
    get_plagiarism_checks, update_achievement
)

router = APIRouter()


@router.post("/submit", response_model=AchievementResponse)
def submit_achievement(
    achievement_data: AchievementCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    achievement = create_achievement(db, current_user.id, achievement_data)
    
    if achievement.content_text or achievement.content_hash:
        achievement = run_plagiarism_check(db, achievement.id)
    
    return achievement


@router.get("/my", response_model=list[AchievementResponse])
def get_my_achievements(
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    return get_achievements_by_user(db, current_user.id, skip, limit)


@router.get("/pending", response_model=list[AchievementResponse])
def get_pending_list(
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(require_role([UserRole.ADMIN, UserRole.SECRETARY])),
    db: Session = Depends(get_db)
):
    branch_id = current_user.branch_id if current_user.role == UserRole.SECRETARY else None
    return get_pending_achievements(db, branch_id, skip, limit)


@router.get("/approved", response_model=list[AchievementResponse])
def get_approved_list(
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    branch_id = current_user.branch_id if is_secretary(current_user) else None
    return get_approved_achievements(db, branch_id, skip, limit)


@router.get("/{achievement_id}", response_model=AchievementResponse)
def get_achievement_detail(
    achievement_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    achievement = get_achievement_by_id(db, achievement_id)
    if not achievement:
        raise HTTPException(status_code=404, detail="党建成果不存在")
    
    if achievement.submitter_id != current_user.id and not is_secretary(current_user):
        raise HTTPException(status_code=403, detail="权限不足")
    
    return achievement


@router.post("/{achievement_id}/review", response_model=AchievementResponse)
def review_achievement_detail(
    achievement_id: int,
    review_data: dict,
    current_user: User = Depends(require_role([UserRole.ADMIN, UserRole.SECRETARY])),
    db: Session = Depends(get_db)
):
    comment = review_data.get("comment", "")
    approved = review_data.get("approved", False)
    
    achievement = review_achievement(
        db, achievement_id, current_user.id, comment, approved
    )
    
    if not achievement:
        raise HTTPException(status_code=404, detail="党建成果不存在")
    
    return achievement


@router.get("/{achievement_id}/plagiarism-checks")
def get_plagiarism_detail(
    achievement_id: int,
    current_user: User = Depends(require_role([UserRole.ADMIN, UserRole.SECRETARY])),
    db: Session = Depends(get_db)
):
    checks = get_plagiarism_checks(db, achievement_id)
    
    return {
        "achievement_id": achievement_id,
        "plagiarism_checks": [
            {
                "id": check.id,
                "compared_achievement_id": check.compared_achievement_id,
                "similarity_score": check.similarity_score,
                "matched_content": check.matched_content,
                "created_at": check.created_at
            }
            for check in checks
        ]
    }


@router.put("/{achievement_id}", response_model=AchievementResponse)
def update_achievement_detail(
    achievement_id: int,
    achievement_data: AchievementCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    achievement = get_achievement_by_id(db, achievement_id)
    if not achievement:
        raise HTTPException(status_code=404, detail="党建成果不存在")
    
    if achievement.submitter_id != current_user.id:
        raise HTTPException(status_code=403, detail="权限不足")
    
    achievement = update_achievement(db, achievement_id, achievement_data)
    
    if achievement and (achievement_data.content_text or achievement_data.content_text is not None):
        achievement = run_plagiarism_check(db, achievement_id)
    
    return achievement


@router.get("/branch/{branch_id}", response_model=list[AchievementResponse])
def get_branch_achievements(
    branch_id: int,
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(require_role([UserRole.ADMIN, UserRole.SECRETARY])),
    db: Session = Depends(get_db)
):
    return get_achievements_by_branch(db, branch_id, skip, limit)
