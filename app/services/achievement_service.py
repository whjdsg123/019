from datetime import date, datetime
from typing import Optional, List
import hashlib
import difflib
from sqlalchemy.orm import Session
from app.models import (
    User, PartyBranch, Achievement, PlagiarismCheck,
    AchievementStatus
)
from app.schemas import AchievementCreate


def calculate_text_hash(text: str) -> str:
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def calculate_similarity(text1: str, text2: str) -> float:
    if not text1 or not text2:
        return 0.0
    
    matcher = difflib.SequenceMatcher(None, text1, text2)
    return matcher.ratio() * 100


def create_achievement(
    db: Session,
    submitter_id: int,
    achievement_data: AchievementCreate
) -> Achievement:
    content_hash = None
    if achievement_data.content_text:
        content_hash = calculate_text_hash(achievement_data.content_text)
    
    submitter = db.query(User).filter(User.id == submitter_id).first()
    
    db_achievement = Achievement(
        submitter_id=submitter_id,
        branch_id=submitter.branch_id if submitter else None,
        title=achievement_data.title,
        description=achievement_data.description,
        achievement_type=achievement_data.achievement_type,
        content_hash=content_hash,
        content_text=achievement_data.content_text,
        status=AchievementStatus.SUBMITTED,
        award_level=achievement_data.award_level,
        award_date=achievement_data.award_date,
        certificate_url=achievement_data.certificate_url
    )
    
    db.add(db_achievement)
    db.commit()
    db.refresh(db_achievement)
    
    return db_achievement


def run_plagiarism_check(
    db: Session,
    achievement_id: int
) -> Optional[Achievement]:
    achievement = db.query(Achievement).filter(Achievement.id == achievement_id).first()
    if not achievement:
        return None
    
    if not achievement.content_text and not achievement.content_hash:
        achievement.status = AchievementStatus.REVIEWING
        db.commit()
        return achievement
    
    existing_achievements = db.query(Achievement).filter(
        Achievement.id != achievement_id,
        Achievement.status == AchievementStatus.APPROVED,
        Achievement.achievement_type == achievement.achievement_type
    ).all()
    
    max_similarity = 0.0
    best_match = None
    matched_content = None
    
    for existing in existing_achievements:
        if existing.content_text and achievement.content_text:
            similarity = calculate_similarity(achievement.content_text, existing.content_text)
            
            if similarity > max_similarity:
                max_similarity = similarity
                best_match = existing
                matched_content = f"与 '{existing.title}' (ID: {existing.id}) 相似度较高"
            
            if similarity > 0:
                check_record = PlagiarismCheck(
                    achievement_id=achievement_id,
                    compared_achievement_id=existing.id,
                    similarity_score=similarity,
                    matched_content=f"与 '{existing.title}' 的相似度: {similarity:.2f}%"
                )
                db.add(check_record)
        elif existing.content_hash and achievement.content_hash:
            if existing.content_hash == achievement.content_hash:
                max_similarity = 100.0
                best_match = existing
                matched_content = f"与 '{existing.title}' (ID: {existing.id}) 内容完全相同"
                
                check_record = PlagiarismCheck(
                    achievement_id=achievement_id,
                    compared_achievement_id=existing.id,
                    similarity_score=100.0,
                    matched_content="内容哈希值完全相同"
                )
                db.add(check_record)
    
    achievement.plagiarism_score = max_similarity
    achievement.plagiarism_report = matched_content
    achievement.status = AchievementStatus.REVIEWING
    
    db.commit()
    db.refresh(achievement)
    
    return achievement


def get_achievement_by_id(db: Session, achievement_id: int) -> Optional[Achievement]:
    return db.query(Achievement).filter(Achievement.id == achievement_id).first()


def get_achievements_by_user(db: Session, user_id: int, skip: int = 0, limit: int = 100):
    return db.query(Achievement).filter(
        Achievement.submitter_id == user_id
    ).order_by(Achievement.created_at.desc()).offset(skip).limit(limit).all()


def get_achievements_by_branch(db: Session, branch_id: int, skip: int = 0, limit: int = 100):
    return db.query(Achievement).filter(
        Achievement.branch_id == branch_id
    ).order_by(Achievement.created_at.desc()).offset(skip).limit(limit).all()


def get_pending_achievements(db: Session, branch_id: Optional[int] = None, skip: int = 0, limit: int = 100):
    query = db.query(Achievement).filter(
        Achievement.status == AchievementStatus.REVIEWING
    )
    
    if branch_id:
        query = query.filter(Achievement.branch_id == branch_id)
    
    return query.order_by(Achievement.created_at).offset(skip).limit(limit).all()


def review_achievement(
    db: Session,
    achievement_id: int,
    reviewer_id: int,
    comment: str,
    approved: bool
) -> Optional[Achievement]:
    achievement = get_achievement_by_id(db, achievement_id)
    if not achievement:
        return None
    
    achievement.reviewer_id = reviewer_id
    achievement.review_comment = comment
    achievement.reviewed_at = datetime.utcnow()
    
    if approved:
        achievement.status = AchievementStatus.APPROVED
    else:
        achievement.status = AchievementStatus.REJECTED
    
    db.commit()
    db.refresh(achievement)
    
    return achievement


def get_approved_achievements(db: Session, branch_id: Optional[int] = None, skip: int = 0, limit: int = 100):
    query = db.query(Achievement).filter(
        Achievement.status == AchievementStatus.APPROVED
    )
    
    if branch_id:
        query = query.filter(Achievement.branch_id == branch_id)
    
    return query.order_by(Achievement.created_at.desc()).offset(skip).limit(limit).all()


def get_plagiarism_checks(db: Session, achievement_id: int) -> List[PlagiarismCheck]:
    return db.query(PlagiarismCheck).filter(
        PlagiarismCheck.achievement_id == achievement_id
    ).order_by(PlagiarismCheck.similarity_score.desc()).all()


def get_achievements_by_type(
    db: Session,
    achievement_type: str,
    branch_id: Optional[int] = None,
    skip: int = 0,
    limit: int = 100
):
    query = db.query(Achievement).filter(
        Achievement.achievement_type == achievement_type,
        Achievement.status == AchievementStatus.APPROVED
    )
    
    if branch_id:
        query = query.filter(Achievement.branch_id == branch_id)
    
    return query.order_by(Achievement.created_at.desc()).offset(skip).limit(limit).all()


def update_achievement(
    db: Session,
    achievement_id: int,
    achievement_data: AchievementCreate
) -> Optional[Achievement]:
    achievement = get_achievement_by_id(db, achievement_id)
    if not achievement:
        return None
    
    if achievement.status not in [AchievementStatus.SUBMITTED, AchievementStatus.REJECTED]:
        return None
    
    update_data = achievement_data.dict(exclude_unset=True)
    for key, value in update_data.items():
        setattr(achievement, key, value)
    
    if achievement_data.content_text:
        achievement.content_hash = calculate_text_hash(achievement_data.content_text)
    
    achievement.status = AchievementStatus.SUBMITTED
    
    db.commit()
    db.refresh(achievement)
    
    return achievement
