from datetime import datetime, timedelta
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
from app.database import SessionLocal
from app.models import User, DuesBudget, ThoughtReport, RoomReservation, MemberStatus, NotificationType
from app.services.notification_service import (
    create_notification, create_todo, create_dues_reminder,
    create_thought_report_reminder, create_meeting_reminder
)
from app.services.dues_service import (
    create_monthly_budget, check_overdue_budgets, get_overdue_months
)
from app.config import settings

scheduler = AsyncIOScheduler()


def get_db():
    db = SessionLocal()
    try:
        return db
    except:
        db.close()
        raise


async def generate_monthly_dues_budgets():
    """每月1号自动生成所有党员的当月党费预算"""
    db = get_db()
    try:
        today = datetime.today()
        year = today.year
        month = today.month
        
        active_members = db.query(User).filter(
            User.status.in_([MemberStatus.ACTIVE_MEMBER, MemberStatus.PROBATIONARY]),
            User.is_active == True
        ).all()
        
        created_count = 0
        for member in active_members:
            budget = create_monthly_budget(db, member.id, year, month)
            if budget:
                created_count += 1
        
        print(f"[{datetime.now()}] 自动生成党费预算: {created_count} 条记录")
        
        create_notification(
            db=db,
            user_id=1,
            title="系统自动任务完成",
            content=f"已成功为 {created_count} 名党员生成 {year}年{month}月 党费预算。",
            notification_type=NotificationType.SYSTEM
        )
        
        db.commit()
    except Exception as e:
        print(f"生成党费预算失败: {e}")
        db.rollback()
    finally:
        db.close()


async def check_dues_overdue():
    """每日检查党费逾期并发送提醒"""
    db = get_db()
    try:
        check_overdue_budgets(db)
        
        today = datetime.today()
        active_members = db.query(User).filter(
            User.status.in_([MemberStatus.ACTIVE_MEMBER, MemberStatus.PROBATIONARY]),
            User.is_active == True
        ).all()
        
        reminder_count = 0
        for member in active_members:
            overdue_budgets = get_overdue_months(db, member.id)
            if overdue_budgets:
                for budget in overdue_budgets:
                    if budget.overdue_days % 7 == 0 or budget.overdue_days == 1:
                        create_dues_reminder(db, member.id, budget)
                        reminder_count += 1
        
        print(f"[{datetime.now()}] 党费逾期提醒: 发送 {reminder_count} 条提醒")
        db.commit()
    except Exception as e:
        print(f"检查党费逾期失败: {e}")
        db.rollback()
    finally:
        db.close()


async def check_thought_report_reminder():
    """每月15号检查思想汇报提交情况并发送提醒"""
    db = get_db()
    try:
        today = datetime.today()
        
        active_members = db.query(User).filter(
            User.status.in_([MemberStatus.ACTIVE_MEMBER, MemberStatus.PROBATIONARY]),
            User.is_active == True
        ).all()
        
        reminder_count = 0
        for member in active_members:
            quarter = (today.month - 1) // 3 + 1
            quarter_months = [quarter * 3 - 2, quarter * 3 - 1, quarter * 3]
            
            submitted = db.query(ThoughtReport).filter(
                ThoughtReport.member_id == member.id,
                ThoughtReport.report_type == "quarterly",
                ThoughtReport.submitted_at >= datetime(today.year, quarter_months[0], 1),
                ThoughtReport.submitted_at < datetime(today.year, quarter_months[-1] + 1, 1) if quarter_months[-1] < 12 else datetime(today.year + 1, 1, 1)
            ).first()
            
            if not submitted and today.day >= 15:
                create_thought_report_reminder(db, member.id, "quarterly")
                reminder_count += 1
        
        print(f"[{datetime.now()}] 思想汇报提醒: 发送 {reminder_count} 条提醒")
        db.commit()
    except Exception as e:
        print(f"检查思想汇报提醒失败: {e}")
        db.rollback()
    finally:
        db.close()


async def check_upcoming_meetings():
    """每日检查即将举行的会议并发送提醒"""
    db = get_db()
    try:
        now = datetime.now()
        tomorrow = now + timedelta(days=1)
        two_days_later = now + timedelta(days=2)
        
        upcoming_reservations = db.query(RoomReservation).filter(
            RoomReservation.status == "approved",
            RoomReservation.start_time >= tomorrow,
            RoomReservation.start_time < two_days_later
        ).all()
        
        reminder_count = 0
        for reservation in upcoming_reservations:
            create_meeting_reminder(db, reservation.member_id, reservation)
            reminder_count += 1
        
        print(f"[{datetime.now()}] 会议提醒: 发送 {reminder_count} 条提醒")
        db.commit()
    except Exception as e:
        print(f"检查会议提醒失败: {e}")
        db.rollback()
    finally:
        db.close()


async def generate_yearly_budgets_at_year_end():
    """每年12月25日生成下一年全年的党费预算"""
    db = get_db()
    try:
        today = datetime.today()
        if today.month == 12 and today.day >= 25:
            next_year = today.year + 1
            
            active_members = db.query(User).filter(
                User.status.in_([MemberStatus.ACTIVE_MEMBER, MemberStatus.PROBATIONARY]),
                User.is_active == True
            ).all()
            
            created_count = 0
            for member in active_members:
                for month in range(1, 13):
                    budget = create_monthly_budget(db, member.id, next_year, month)
                    if budget:
                        created_count += 1
            
            print(f"[{datetime.now()}] 预生成下年度党费预算: {created_count} 条记录")
            
            create_notification(
                db=db,
                user_id=1,
                title="系统自动任务完成",
                content=f"已成功预生成 {next_year}年度党费预算，共 {created_count} 条记录。",
                notification_type=NotificationType.SYSTEM
            )
            
            db.commit()
    except Exception as e:
        print(f"预生成年度党费预算失败: {e}")
        db.rollback()
    finally:
        db.close()


def start_scheduler():
    """启动定时任务调度器"""
    
    scheduler.add_job(
        generate_monthly_dues_budgets,
        trigger=CronTrigger(day=1, hour=1, minute=0),
        id="generate_monthly_dues",
        name="每月生成党费预算",
        replace_existing=True
    )
    
    scheduler.add_job(
        check_dues_overdue,
        trigger=CronTrigger(hour=9, minute=0),
        id="check_dues_overdue_daily",
        name="每日检查党费逾期",
        replace_existing=True
    )
    
    scheduler.add_job(
        check_thought_report_reminder,
        trigger=CronTrigger(day=15, hour=10, minute=0),
        id="check_thought_report_monthly",
        name="每月检查思想汇报",
        replace_existing=True
    )
    
    scheduler.add_job(
        check_upcoming_meetings,
        trigger=CronTrigger(hour=8, minute=30),
        id="check_upcoming_meetings_daily",
        name="每日检查即将举行的会议",
        replace_existing=True
    )
    
    scheduler.add_job(
        generate_yearly_budgets_at_year_end,
        trigger=CronTrigger(month=12, day=25, hour=2, minute=0),
        id="generate_yearly_budgets",
        name="预生成下年度党费预算",
        replace_existing=True
    )
    
    scheduler.start()
    print("定时任务调度器已启动")


def shutdown_scheduler():
    """关闭定时任务调度器"""
    if scheduler.running:
        scheduler.shutdown()
        print("定时任务调度器已关闭")
