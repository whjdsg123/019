from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User, UserRole, MeetingRoom, ReservationStatus
from app.schemas import MeetingRoomCreate, MeetingRoomResponse, RoomReservationCreate, RoomReservationResponse, CheckInResponse
from app.core.security import get_current_active_user, require_role, is_secretary
from app.services import (
    get_room_by_id, get_all_rooms, get_rooms_by_branch, create_room,
    check_room_availability, create_reservation,
    get_reservation_by_id, get_reservations_by_user, get_reservations_by_room,
    get_pending_reservations, review_reservation, cancel_reservation,
    check_in, check_out, get_check_ins_by_reservation, get_room_schedule
)

router = APIRouter()


@router.post("/rooms", response_model=MeetingRoomResponse)
def create_new_room(
    room_data: MeetingRoomCreate,
    current_user: User = Depends(require_role([UserRole.ADMIN])),
    db: Session = Depends(get_db)
):
    return create_room(db, room_data)


@router.get("/rooms", response_model=list[MeetingRoomResponse])
def list_rooms(
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    return get_all_rooms(db, skip, limit)


@router.get("/rooms/my-branch", response_model=list[MeetingRoomResponse])
def list_my_branch_rooms(
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    if not current_user.branch_id:
        return []
    return get_rooms_by_branch(db, current_user.branch_id, skip, limit)


@router.get("/rooms/{room_id}", response_model=MeetingRoomResponse)
def get_room_detail(
    room_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    room = get_room_by_id(db, room_id)
    if not room:
        raise HTTPException(status_code=404, detail="活动室不存在")
    return room


@router.get("/rooms/{room_id}/availability")
def check_availability(
    room_id: int,
    start_time: datetime = Query(...),
    end_time: datetime = Query(...),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    available = check_room_availability(db, room_id, start_time, end_time)
    return {"available": available}


@router.get("/rooms/{room_id}/schedule")
def get_room_schedule_api(
    room_id: int,
    start_date: datetime = Query(...),
    end_date: datetime = Query(...),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    reservations = get_room_schedule(db, room_id, start_date, end_date)
    return [
        {
            "id": r.id,
            "title": r.title,
            "start_time": r.start_time,
            "end_time": r.end_time,
            "status": r.status.value
        }
        for r in reservations
    ]


@router.post("/reservations", response_model=RoomReservationResponse)
def create_new_reservation(
    reservation_data: RoomReservationCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    from app.services import has_overdue_dues
    
    if has_overdue_dues(db, current_user.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="存在党费欠费，禁止预约活动室参加组织活动"
        )
    
    reservation = create_reservation(db, current_user.id, reservation_data)
    if not reservation:
        raise HTTPException(status_code=400, detail="预约失败，请检查时间是否冲突或权限是否足够")
    
    return reservation


@router.get("/reservations/my", response_model=list[RoomReservationResponse])
def get_my_reservations(
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    return get_reservations_by_user(db, current_user.id, skip, limit)


@router.get("/reservations/{reservation_id}", response_model=RoomReservationResponse)
def get_reservation_detail(
    reservation_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    reservation = get_reservation_by_id(db, reservation_id)
    if not reservation:
        raise HTTPException(status_code=404, detail="预约不存在")
    
    if reservation.member_id != current_user.id and not is_secretary(current_user):
        raise HTTPException(status_code=403, detail="权限不足")
    
    return reservation


@router.get("/reservations/pending", response_model=list[RoomReservationResponse])
def get_pending_reservations_api(
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(require_role([UserRole.ADMIN, UserRole.SECRETARY])),
    db: Session = Depends(get_db)
):
    branch_id = current_user.branch_id if current_user.role == UserRole.SECRETARY else None
    return get_pending_reservations(db, branch_id, skip, limit)


@router.post("/reservations/{reservation_id}/review", response_model=RoomReservationResponse)
def review_reservation_api(
    reservation_id: int,
    review_data: dict,
    current_user: User = Depends(require_role([UserRole.ADMIN, UserRole.SECRETARY])),
    db: Session = Depends(get_db)
):
    comment = review_data.get("comment", "")
    approved = review_data.get("approved", False)
    
    reservation = review_reservation(
        db, reservation_id, current_user.id, comment, approved
    )
    
    if not reservation:
        raise HTTPException(status_code=404, detail="预约不存在")
    
    return reservation


@router.post("/reservations/{reservation_id}/cancel", response_model=RoomReservationResponse)
def cancel_reservation_api(
    reservation_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    reservation = cancel_reservation(db, reservation_id, current_user.id)
    if not reservation:
        raise HTTPException(status_code=400, detail="取消失败")
    
    return reservation


@router.post("/reservations/{reservation_id}/check-in", response_model=CheckInResponse)
def check_in_api(
    reservation_id: int,
    check_in_data: dict,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    check_in_code = check_in_data.get("check_in_code")
    check_in_method = check_in_data.get("check_in_method", "qr_code")
    
    record = check_in(
        db, reservation_id, current_user.id, check_in_code, check_in_method
    )
    
    if not record:
        raise HTTPException(status_code=400, detail="签到失败")
    
    return record


@router.post("/reservations/{reservation_id}/check-out", response_model=CheckInResponse)
def check_out_api(
    reservation_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    record = check_out(db, reservation_id, current_user.id)
    if not record:
        raise HTTPException(status_code=400, detail="签退失败")
    
    return record


@router.get("/reservations/{reservation_id}/check-ins", response_model=list[CheckInResponse])
def get_check_ins(
    reservation_id: int,
    current_user: User = Depends(require_role([UserRole.ADMIN, UserRole.SECRETARY])),
    db: Session = Depends(get_db)
):
    return get_check_ins_by_reservation(db, reservation_id)
