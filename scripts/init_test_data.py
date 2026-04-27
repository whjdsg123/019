from datetime import datetime, timedelta
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy.orm import Session
from app.database import SessionLocal, engine, Base
from app.models import (
    User, UserRole, PartyBranch, MemberStatus,
    ApplicationStage, DuesStatus, AchievementStatus,
    ReservationStatus, NotificationType
)
from app.core.security import get_password_hash
from app.services import (
    create_user, create_branch, create_member_application,
    create_monthly_budget, create_achievement, create_room,
    create_reservation, create_notification, create_todo
)


def init_test_data():
    print("开始初始化测试数据...")
    
    Base.metadata.create_all(bind=engine)
    
    db: Session = SessionLocal()
    
    try:
        print("创建党支部...")
        branch1 = create_branch(db, type('obj', (object,), {
            'name': '第一党支部',
            'description': '机关第一党支部'
        })())
        
        branch2 = create_branch(db, type('obj', (object,), {
            'name': '第二党支部',
            'description': '机关第二党支部'
        })())
        
        print("创建管理员用户...")
        admin_password = "admin123"
        admin = User(
            username="admin",
            password_hash=get_password_hash(admin_password),
            real_name="系统管理员",
            phone="13800000000",
            email="admin@example.com",
            role=UserRole.ADMIN,
            status=MemberStatus.ACTIVE_MEMBER,
            is_active=True,
            join_date=datetime(2020, 1, 1)
        )
        db.add(admin)
        db.commit()
        
        print("创建支部书记...")
        secretary_password = "secretary123"
        secretary = User(
            username="secretary",
            password_hash=get_password_hash(secretary_password),
            real_name="张书记",
            phone="13800000001",
            email="secretary@example.com",
            role=UserRole.SECRETARY,
            status=MemberStatus.ACTIVE_MEMBER,
            branch_id=branch1.id,
            is_active=True,
            join_date=datetime(2021, 1, 1),
            salary_base=8000.0
        )
        db.add(secretary)
        db.commit()
        
        branch1.secretary_id = secretary.id
        db.commit()
        
        print("创建普通党员...")
        member_password = "member123"
        member = User(
            username="member",
            password_hash=get_password_hash(member_password),
            real_name="李党员",
            phone="13800000002",
            email="member@example.com",
            role=UserRole.MEMBER,
            status=MemberStatus.ACTIVE_MEMBER,
            branch_id=branch1.id,
            is_active=True,
            join_date=datetime(2022, 1, 1),
            salary_base=5000.0
        )
        db.add(member)
        db.commit()
        
        print("创建入党申请人...")
        applicant_password = "applicant123"
        applicant = User(
            username="applicant",
            password_hash=get_password_hash(applicant_password),
            real_name="王申请",
            phone="13800000003",
            email="applicant@example.com",
            role=UserRole.APPLICANT,
            status=MemberStatus.APPLICANT,
            is_active=True
        )
        db.add(applicant)
        db.commit()
        
        print("创建党费预算...")
        today = datetime.today()
        create_monthly_budget(db, member.id, today.year, today.month)
        create_monthly_budget(db, member.id, today.year, today.month - 1 if today.month > 1 else 12)
        
        print("创建活动室...")
        room1 = create_room(db, type('obj', (object,), {
            'name': '第一会议室',
            'branch_id': branch1.id,
            'capacity': 30,
            'location': '3楼301室',
            'description': '可容纳30人的中型会议室',
            'has_projector': True,
            'has_whiteboard': True,
            'has_microphone': True,
            'access_level': 'branch'
        })())
        
        room2 = create_room(db, type('obj', (object,), {
            'name': '党员活动室',
            'branch_id': None,
            'capacity': 50,
            'location': '5楼501室',
            'description': '大型党员活动室，全支部可用',
            'has_projector': True,
            'has_whiteboard': True,
            'has_microphone': True,
            'access_level': 'all'
        })())
        
        print("创建测试通知...")
        create_notification(
            db, member.id,
            title="党费缴纳提醒",
            content=f"请及时缴纳{today.year}年{today.month}月的党费。",
            notification_type=NotificationType.DUES
        )
        
        create_todo(
            db, member.id,
            title="提交季度思想汇报",
            description="请于本月底前提交本季度思想汇报。",
            todo_type="thought_report",
            due_date=datetime(today.year, today.month, 28),
            priority=2
        )
        
        print("\n" + "="*50)
        print("测试数据初始化完成！")
        print("="*50)
        print("\n创建的测试账户：")
        print(f"  管理员: username=admin, password={admin_password}")
        print(f"  支部书记: username=secretary, password={secretary_password}")
        print(f"  普通党员: username=member, password={member_password}")
        print(f"  入党申请人: username=applicant, password={applicant_password}")
        print("\n创建的党支部：")
        print(f"  第一党支部 (ID: {branch1.id})")
        print(f"  第二党支部 (ID: {branch2.id})")
        print("\n创建的活动室：")
        print(f"  第一会议室 (ID: {room1.id})")
        print(f"  党员活动室 (ID: {room2.id})")
        print("\n" + "="*50)
        print("启动命令: uvicorn app.main:app --reload")
        print("API文档地址: http://127.0.0.1:8000/docs")
        print("="*50)
        
    except Exception as e:
        print(f"初始化失败: {e}")
        import traceback
        traceback.print_exc()
        db.rollback()
    finally:
        db.close()


if __name__ == "__main__":
    init_test_data()
