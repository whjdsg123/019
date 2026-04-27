from datetime import datetime, timedelta
from typing import Optional, List
from sqlalchemy.orm import Session
from app.models import (
    User, Notification, TodoItem, NotificationType,
    DuesBudget, ThoughtReport, RoomReservation, MemberApplication
)


def create_notification(
    db: Session,
    user_id: int,
    title: str,
    content: Optional[str] = None,
    notification_type: NotificationType = NotificationType.SYSTEM,
    related_type: Optional[str] = None,
    related_id: Optional[int] = None
) -> Notification:
    notification = Notification(
        user_id=user_id,
        title=title,
        content=content,
        notification_type=notification_type,
        related_type=related_type,
        related_id=related_id
    )
    db.add(notification)
    db.commit()
    db.refresh(notification)
    
    return notification


def get_notification_by_id(db: Session, notification_id: int) -> Optional[Notification]:
    return db.query(Notification).filter(Notification.id == notification_id).first()


def get_notifications_by_user(
    db: Session,
    user_id: int,
    is_read: Optional[bool] = None,
    skip: int = 0,
    limit: int = 100
) -> List[Notification]:
    query = db.query(Notification).filter(Notification.user_id == user_id)
    
    if is_read is not None:
        query = query.filter(Notification.is_read == is_read)
    
    return query.order_by(Notification.created_at.desc()).offset(skip).limit(limit).all()


def mark_notification_as_read(
    db: Session,
    notification_id: int,
    user_id: int
) -> Optional[Notification]:
    notification = get_notification_by_id(db, notification_id)
    if not notification or notification.user_id != user_id:
        return None
    
    notification.is_read = True
    notification.read_at = datetime.utcnow()
    
    db.commit()
    db.refresh(notification)
    
    return notification


def mark_all_notifications_as_read(db: Session, user_id: int):
    db.query(Notification).filter(
        Notification.user_id == user_id,
        Notification.is_read == False
    ).update(
        {Notification.is_read: True, Notification.read_at: datetime.utcnow()}
    )
    db.commit()


def get_unread_count(db: Session, user_id: int) -> int:
    return db.query(Notification).filter(
        Notification.user_id == user_id,
        Notification.is_read == False
    ).count()


def create_dues_reminder(db: Session, member_id: int, budget: DuesBudget):
    title = f"党费缴纳提醒 - {budget.year}年{budget.month}月"
    content = f"您{budget.year}年{budget.month}月的党费{budget.monthly_amount}元尚未缴纳，请及时缴纳。"
    
    create_notification(
        db=db,
        user_id=member_id,
        title=title,
        content=content,
        notification_type=NotificationType.DUES,
        related_type="dues_budget",
        related_id=budget.id
    )
    
    create_todo(
        db=db,
        user_id=member_id,
        title=title,
        description=content,
        todo_type="dues",
        due_date=datetime(budget.year, budget.month, 25),
        priority=2,
        related_type="dues_budget",
        related_id=budget.id
    )


def create_thought_report_reminder(db: Session, member_id: int, report_type: str = "quarterly"):
    type_names = {
        "monthly": "月度",
        "quarterly": "季度",
        "yearly": "年度"
    }
    type_name = type_names.get(report_type, "定期")
    
    title = f"思想汇报提醒 - {type_name}思想汇报"
    content = f"请及时提交您的{type_name}思想汇报。"
    
    create_notification(
        db=db,
        user_id=member_id,
        title=title,
        content=content,
        notification_type=NotificationType.THOUGHT_REPORT
    )
    
    create_todo(
        db=db,
        user_id=member_id,
        title=title,
        description=content,
        todo_type="thought_report",
        priority=1,
        related_type="thought_report"
    )


def create_meeting_reminder(db: Session, member_id: int, reservation: RoomReservation):
    title = f"组织生活提醒 - {reservation.title}"
    content = f"您预约的' {reservation.title}'将于{reservation.start_time.strftime('%Y-%m-%d %H:%M')}开始，请准时参加。签到码：{reservation.check_in_code}"
    
    create_notification(
        db=db,
        user_id=member_id,
        title=title,
        content=content,
        notification_type=NotificationType.MEETING,
        related_type="room_reservation",
        related_id=reservation.id
    )


def create_achievement_notification(
    db: Session,
    member_id: int,
    achievement_title: str,
    status: str,
    comment: Optional[str] = None
):
    if status == "approved":
        title = f"党建成果审核通过 - {achievement_title}"
        content = f"您提交的党建成果'{achievement_title}'已审核通过。"
    else:
        title = f"党建成果审核未通过 - {achievement_title}"
        content = f"您提交的党建成果'{achievement_title}'审核未通过。审核意见：{comment or '无'}"
    
    create_notification(
        db=db,
        user_id=member_id,
        title=title,
        content=content,
        notification_type=NotificationType.ACHIEVEMENT
    )


def create_application_notification(
    db: Session,
    member_id: int,
    stage: str,
    status: str,
    comment: Optional[str] = None
):
    stage_names = {
        "submitted": "入党申请",
        "branch_review": "党支部审查",
        "committee_approval": "党委审批",
        "active_member": "确定为积极分子",
        "probationary": "确定为预备党员",
        "full_member": "转为正式党员"
    }
    
    stage_name = stage_names.get(stage, stage)
    
    if status == "approved":
        title = f"{stage_name} - 通过"
        content = f"您的{stage_name}已通过。"
    else:
        title = f"{stage_name} - 未通过"
        content = f"您的{stage_name}未通过。意见：{comment or '无'}"
    
    create_notification(
        db=db,
        user_id=member_id,
        title=title,
        content=content,
        notification_type=NotificationType.SYSTEM
    )


def create_todo(
    db: Session,
    user_id: int,
    title: str,
    description: Optional[str] = None,
    todo_type: str = "general",
    due_date: Optional[datetime] = None,
    priority: int = 1,
    related_type: Optional[str] = None,
    related_id: Optional[int] = None
) -> TodoItem:
    todo = TodoItem(
        user_id=user_id,
        title=title,
        description=description,
        todo_type=todo_type,
        due_date=due_date,
        priority=priority,
        related_type=related_type,
        related_id=related_id
    )
    db.add(todo)
    db.commit()
    db.refresh(todo)
    
    return todo


def get_todo_by_id(db: Session, todo_id: int) -> Optional[TodoItem]:
    return db.query(TodoItem).filter(TodoItem.id == todo_id).first()


def get_todos_by_user(
    db: Session,
    user_id: int,
    is_completed: Optional[bool] = None,
    skip: int = 0,
    limit: int = 100
) -> List[TodoItem]:
    query = db.query(TodoItem).filter(TodoItem.user_id == user_id)
    
    if is_completed is not None:
        query = query.filter(TodoItem.is_completed == is_completed)
    
    return query.order_by(TodoItem.priority.desc(), TodoItem.due_date.asc()).offset(skip).limit(limit).all()


def complete_todo(
    db: Session,
    todo_id: int,
    user_id: int
) -> Optional[TodoItem]:
    todo = get_todo_by_id(db, todo_id)
    if not todo or todo.user_id != user_id:
        return None
    
    todo.is_completed = True
    todo.completed_at = datetime.utcnow()
    
    db.commit()
    db.refresh(todo)
    
    return todo


def get_pending_todos_count(db: Session, user_id: int) -> int:
    return db.query(TodoItem).filter(
        TodoItem.user_id == user_id,
        TodoItem.is_completed == False
    ).count()


def get_overdue_todos(db: Session, user_id: int) -> List[TodoItem]:
    now = datetime.utcnow()
    return db.query(TodoItem).filter(
        TodoItem.user_id == user_id,
        TodoItem.is_completed == False,
        TodoItem.due_date < now
    ).order_by(TodoItem.due_date).all()


def delete_todo(
    db: Session,
    todo_id: int,
    user_id: int
) -> bool:
    todo = get_todo_by_id(db, todo_id)
    if not todo or todo.user_id != user_id:
        return False
    
    db.delete(todo)
    db.commit()
    
    return True
