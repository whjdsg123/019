from datetime import datetime, timedelta
from typing import Optional, List
import random
import string
import qrcode
import io
import base64
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_
from app.models import (
    User, MeetingRoom, RoomReservation, CheckInRecord,
    ReservationStatus, UserRole, NotificationType
)
from app.schemas import RoomReservationCreate, MeetingRoomCreate
from app.services.notification_service import create_notification, create_todo


def generate_check_in_code(length: int = 8) -> str:
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=length))


def generate_qr_code(data: str) -> str:
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=10,
        border=4,
    )
    qr.add_data(data)
    qr.make(fit=True)
    
    img = qr.make_image(fill_color="black", back_color="white")
    
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    buffer.seek(0)
    
    qr_base64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
    return f"data:image/png;base64,{qr_base64}"


def get_room_by_id(db: Session, room_id: int) -> Optional[MeetingRoom]:
    return db.query(MeetingRoom).filter(
        MeetingRoom.id == room_id,
        MeetingRoom.is_active == True
    ).first()


def get_all_rooms(db: Session, skip: int = 0, limit: int = 100):
    return db.query(MeetingRoom).filter(
        MeetingRoom.is_active == True
    ).offset(skip).limit(limit).all()


def get_rooms_by_branch(db: Session, branch_id: int, skip: int = 0, limit: int = 100):
    return db.query(MeetingRoom).filter(
        MeetingRoom.branch_id == branch_id,
        MeetingRoom.is_active == True
    ).offset(skip).limit(limit).all()


def create_room(db: Session, room_data: MeetingRoomCreate) -> MeetingRoom:
    db_room = MeetingRoom(
        name=room_data.name,
        branch_id=room_data.branch_id,
        capacity=room_data.capacity,
        location=room_data.location,
        description=room_data.description,
        has_projector=room_data.has_projector,
        has_whiteboard=room_data.has_whiteboard,
        has_microphone=room_data.has_microphone,
        access_level=room_data.access_level
    )
    db.add(db_room)
    db.commit()
    db.refresh(db_room)
    return db_room


def check_room_availability(
    db: Session,
    room_id: int,
    start_time: datetime,
    end_time: datetime,
    exclude_reservation_id: Optional[int] = None
) -> bool:
    query = db.query(RoomReservation).filter(
        RoomReservation.room_id == room_id,
        RoomReservation.status.in_([
            ReservationStatus.PENDING,
            ReservationStatus.APPROVED
        ]),
        or_(
            and_(
                RoomReservation.start_time <= start_time,
                RoomReservation.end_time > start_time
            ),
            and_(
                RoomReservation.start_time < end_time,
                RoomReservation.end_time >= end_time
            ),
            and_(
                RoomReservation.start_time >= start_time,
                RoomReservation.end_time <= end_time
            )
        )
    )
    
    if exclude_reservation_id:
        query = query.filter(RoomReservation.id != exclude_reservation_id)
    
    conflicting = query.first()
    
    return conflicting is None


def can_user_access_room(db: Session, user: User, room: MeetingRoom) -> bool:
    if user.role == UserRole.ADMIN:
        return True
    
    if room.access_level == "all":
        return True
    
    if room.access_level == "branch" and user.branch_id == room.branch_id:
        return True
    
    return False


def create_reservation(
    db: Session,
    member_id: int,
    reservation_data: RoomReservationCreate
) -> Optional[RoomReservation]:
    room = get_room_by_id(db, reservation_data.room_id)
    if not room:
        return None
    
    member = db.query(User).filter(User.id == member_id).first()
    if not member:
        return None
    
    if not can_user_access_room(db, member, room):
        return None
    
    if not check_room_availability(
        db,
        reservation_data.room_id,
        reservation_data.start_time,
        reservation_data.end_time
    ):
        return None
    
    if reservation_data.participant_count > room.capacity:
        return None
    
    check_in_code = generate_check_in_code()
    qr_data = f"checkin:{check_in_code}:{reservation_data.room_id}"
    qr_code_url = generate_qr_code(qr_data)
    
    db_reservation = RoomReservation(
        room_id=reservation_data.room_id,
        member_id=member_id,
        title=reservation_data.title,
        description=reservation_data.description,
        participant_count=reservation_data.participant_count,
        start_time=reservation_data.start_time,
        end_time=reservation_data.end_time,
        status=ReservationStatus.PENDING,
        check_in_code=check_in_code,
        qr_code_url=qr_code_url
    )
    
    db.add(db_reservation)
    db.commit()
    db.refresh(db_reservation)
    
    create_notification(
        db=db,
        user_id=member_id,
        title="活动室预约申请已提交",
        content=f"您的活动室预约'{reservation_data.title}'已提交，请等待党支部审批。时间：{reservation_data.start_time.strftime('%Y-%m-%d %H:%M')}",
        notification_type=NotificationType.ROOM
    )
    
    create_todo(
        db=db,
        user_id=member_id,
        title="等待活动室预约审批",
        description=f"您的活动室预约'{reservation_data.title}'正在等待审批。",
        todo_type="room",
        due_date=reservation_data.start_time,
        priority=2
    )
    
    return db_reservation


def get_reservation_by_id(db: Session, reservation_id: int) -> Optional[RoomReservation]:
    return db.query(RoomReservation).filter(RoomReservation.id == reservation_id).first()


def get_reservations_by_user(db: Session, user_id: int, skip: int = 0, limit: int = 100):
    return db.query(RoomReservation).filter(
        RoomReservation.member_id == user_id
    ).order_by(RoomReservation.start_time.desc()).offset(skip).limit(limit).all()


def get_reservations_by_room(db: Session, room_id: int, skip: int = 0, limit: int = 100):
    return db.query(RoomReservation).filter(
        RoomReservation.room_id == room_id
    ).order_by(RoomReservation.start_time.desc()).offset(skip).limit(limit).all()


def get_pending_reservations(db: Session, branch_id: Optional[int] = None, skip: int = 0, limit: int = 100):
    query = db.query(RoomReservation).filter(
        RoomReservation.status == ReservationStatus.PENDING
    ).join(MeetingRoom).filter(MeetingRoom.is_active == True)
    
    if branch_id:
        query = query.filter(MeetingRoom.branch_id == branch_id)
    
    return query.order_by(RoomReservation.start_time).offset(skip).limit(limit).all()


def review_reservation(
    db: Session,
    reservation_id: int,
    reviewer_id: int,
    comment: str,
    approved: bool
) -> Optional[RoomReservation]:
    reservation = get_reservation_by_id(db, reservation_id)
    if not reservation:
        return None
    
    if reservation.status != ReservationStatus.PENDING:
        return None
    
    reservation.reviewer_id = reviewer_id
    reservation.review_comment = comment
    reservation.reviewed_at = datetime.utcnow()
    
    if approved:
        reservation.status = ReservationStatus.APPROVED
        
        create_notification(
            db=db,
            user_id=reservation.member_id,
            title="活动室预约已批准",
            content=f"您的活动室预约'{reservation.title}'已批准。签到码：{reservation.check_in_code}。时间：{reservation.start_time.strftime('%Y-%m-%d %H:%M')}",
            notification_type=NotificationType.ROOM
        )
        
        create_todo(
            db=db,
            user_id=reservation.member_id,
            title=f"活动准备 - {reservation.title}",
            description=f"请准时参加'{reservation.title}'活动。签到码：{reservation.check_in_code}",
            todo_type="room",
            due_date=reservation.start_time,
            priority=2
        )
    else:
        reservation.status = ReservationStatus.REJECTED
        
        create_notification(
            db=db,
            user_id=reservation.member_id,
            title="活动室预约未通过",
            content=f"您的活动室预约'{reservation.title}'未通过审批。意见：{comment}",
            notification_type=NotificationType.ROOM
        )
    
    db.commit()
    db.refresh(reservation)
    
    return reservation


def cancel_reservation(
    db: Session,
    reservation_id: int,
    user_id: int
) -> Optional[RoomReservation]:
    reservation = get_reservation_by_id(db, reservation_id)
    if not reservation:
        return None
    
    if reservation.member_id != user_id:
        return None
    
    if reservation.status not in [ReservationStatus.PENDING, ReservationStatus.APPROVED]:
        return None
    
    reservation.status = ReservationStatus.CANCELLED
    
    db.commit()
    db.refresh(reservation)
    
    create_notification(
        db=db,
        user_id=user_id,
        title="活动室预约已取消",
        content=f"您的活动室预约'{reservation.title}'已取消。",
        notification_type=NotificationType.ROOM
    )
    
    return reservation


def check_in(
    db: Session,
    reservation_id: int,
    member_id: int,
    check_in_code: Optional[str] = None,
    check_in_method: str = "qr_code"
) -> Optional[CheckInRecord]:
    reservation = get_reservation_by_id(db, reservation_id)
    if not reservation:
        return None
    
    if reservation.status != ReservationStatus.APPROVED:
        return None
    
    if check_in_code and reservation.check_in_code != check_in_code:
        return None
    
    now = datetime.utcnow()
    
    if now < reservation.start_time - timedelta(minutes=30):
        return None
    
    existing_check_in = db.query(CheckInRecord).filter(
        CheckInRecord.reservation_id == reservation_id,
        CheckInRecord.member_id == member_id,
        CheckInRecord.check_out_time == None
    ).first()
    
    if existing_check_in:
        return existing_check_in
    
    if not reservation.actual_start_time:
        reservation.actual_start_time = now
    
    check_in_record = CheckInRecord(
        reservation_id=reservation_id,
        member_id=member_id,
        check_in_time=now,
        check_in_method=check_in_method
    )
    
    db.add(check_in_record)
    db.commit()
    db.refresh(check_in_record)
    db.refresh(reservation)
    
    create_notification(
        db=db,
        user_id=member_id,
        title="签到成功",
        content=f"您已成功签到参加'{reservation.title}'。签到时间：{now.strftime('%Y-%m-%d %H:%M')}",
        notification_type=NotificationType.MEETING
    )
    
    return check_in_record


def check_out(
    db: Session,
    reservation_id: int,
    member_id: int
) -> Optional[CheckInRecord]:
    check_in_record = db.query(CheckInRecord).filter(
        CheckInRecord.reservation_id == reservation_id,
        CheckInRecord.member_id == member_id,
        CheckInRecord.check_out_time == None
    ).first()
    
    if not check_in_record:
        return None
    
    now = datetime.utcnow()
    check_in_record.check_out_time = now
    
    duration = now - check_in_record.check_in_time
    check_in_record.duration_minutes = int(duration.total_seconds() / 60)
    
    reservation = get_reservation_by_id(db, reservation_id)
    if reservation:
        all_check_ins = db.query(CheckInRecord).filter(
            CheckInRecord.reservation_id == reservation_id
        ).all()
        
        if all(c.check_out_time for c in all_check_ins):
            reservation.actual_end_time = now
            
            if reservation.actual_start_time:
                total_duration = now - reservation.actual_start_time
                reservation.actual_duration_minutes = int(total_duration.total_seconds() / 60)
            
            reservation.status = ReservationStatus.COMPLETED
            
            create_notification(
                db=db,
                user_id=reservation.member_id,
                title="活动已结束",
                content=f"'{reservation.title}'活动已结束。实际时长：{reservation.actual_duration_minutes}分钟。",
                notification_type=NotificationType.MEETING
            )
        
        db.commit()
        db.refresh(reservation)
    
    db.commit()
    db.refresh(check_in_record)
    
    create_notification(
        db=db,
        user_id=member_id,
        title="签退成功",
        content=f"您已成功签退。活动时长：{check_in_record.duration_minutes}分钟。",
        notification_type=NotificationType.MEETING
    )
    
    return check_in_record


def get_check_ins_by_reservation(db: Session, reservation_id: int) -> List[CheckInRecord]:
    return db.query(CheckInRecord).filter(
        CheckInRecord.reservation_id == reservation_id
    ).order_by(CheckInRecord.check_in_time).all()


def get_room_schedule(
    db: Session,
    room_id: int,
    start_date: datetime,
    end_date: datetime
) -> List[RoomReservation]:
    return db.query(RoomReservation).filter(
        RoomReservation.room_id == room_id,
        RoomReservation.status.in_([
            ReservationStatus.PENDING,
            ReservationStatus.APPROVED
        ]),
        RoomReservation.start_time >= start_date,
        RoomReservation.start_time <= end_date
    ).order_by(RoomReservation.start_time).all()
