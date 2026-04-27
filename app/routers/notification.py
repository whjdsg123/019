from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User, UserRole
from app.schemas import NotificationResponse, TodoItemCreate, TodoItemResponse
from app.core.security import get_current_active_user, require_role
from app.services import (
    get_notification_by_id, get_notifications_by_user,
    mark_notification_as_read, mark_all_notifications_as_read, get_unread_count,
    get_todo_by_id, get_todos_by_user, complete_todo,
    get_pending_todos_count, get_overdue_todos, delete_todo, create_todo
)

router = APIRouter()


@router.get("/notifications", response_model=list[NotificationResponse])
def get_my_notifications(
    is_read: bool = None,
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    return get_notifications_by_user(db, current_user.id, is_read, skip, limit)


@router.get("/notifications/unread-count")
def get_my_unread_count(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    count = get_unread_count(db, current_user.id)
    return {"unread_count": count}


@router.get("/notifications/{notification_id}", response_model=NotificationResponse)
def get_notification(
    notification_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    notification = get_notification_by_id(db, notification_id)
    if not notification:
        raise HTTPException(status_code=404, detail="通知不存在")
    
    if notification.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="权限不足")
    
    return notification


@router.put("/notifications/{notification_id}/read", response_model=NotificationResponse)
def mark_as_read(
    notification_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    notification = mark_notification_as_read(db, notification_id, current_user.id)
    if not notification:
        raise HTTPException(status_code=404, detail="通知不存在")
    
    return notification


@router.put("/notifications/mark-all-read")
def mark_all_read(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    mark_all_notifications_as_read(db, current_user.id)
    return {"message": "所有通知已标记为已读"}


@router.post("/todos", response_model=TodoItemResponse)
def create_new_todo(
    todo_data: TodoItemCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    return create_todo(
        db=db,
        user_id=current_user.id,
        title=todo_data.title,
        description=todo_data.description,
        todo_type=todo_data.todo_type,
        due_date=todo_data.due_date,
        priority=todo_data.priority
    )


@router.get("/todos", response_model=list[TodoItemResponse])
def get_my_todos(
    is_completed: bool = None,
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    return get_todos_by_user(db, current_user.id, is_completed, skip, limit)


@router.get("/todos/pending-count")
def get_my_pending_todos_count(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    count = get_pending_todos_count(db, current_user.id)
    return {"pending_count": count}


@router.get("/todos/overdue", response_model=list[TodoItemResponse])
def get_my_overdue_todos(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    return get_overdue_todos(db, current_user.id)


@router.get("/todos/{todo_id}", response_model=TodoItemResponse)
def get_todo(
    todo_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    todo = get_todo_by_id(db, todo_id)
    if not todo:
        raise HTTPException(status_code=404, detail="待办事项不存在")
    
    if todo.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="权限不足")
    
    return todo


@router.put("/todos/{todo_id}/complete", response_model=TodoItemResponse)
def complete_my_todo(
    todo_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    todo = complete_todo(db, todo_id, current_user.id)
    if not todo:
        raise HTTPException(status_code=404, detail="待办事项不存在")
    
    return todo


@router.delete("/todos/{todo_id}")
def delete_my_todo(
    todo_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    success = delete_todo(db, todo_id, current_user.id)
    if not success:
        raise HTTPException(status_code=404, detail="待办事项不存在")
    
    return {"message": "待办事项已删除"}


@router.get("/summary")
def get_notification_summary(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    unread_count = get_unread_count(db, current_user.id)
    pending_todos = get_pending_todos_count(db, current_user.id)
    overdue_todos = get_overdue_todos(db, current_user.id)
    
    return {
        "unread_notifications": unread_count,
        "pending_todos": pending_todos,
        "overdue_todos_count": len(overdue_todos),
        "overdue_todos": [
            {
                "id": todo.id,
                "title": todo.title,
                "due_date": todo.due_date,
                "priority": todo.priority
            }
            for todo in overdue_todos
        ]
    }
