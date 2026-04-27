from datetime import date, datetime, timedelta
from typing import Optional, List
from sqlalchemy.orm import Session
from app.models import User, DuesBudget, DuesRecord, DuesStatus, MemberStatus, NotificationType
from app.config import settings
from app.services.notification_service import create_todo, create_notification


def calculate_monthly_dues(salary_base: float) -> float:
    if salary_base <= 3000:
        return salary_base * settings.DUES_RATE_3000
    elif salary_base <= 5000:
        return salary_base * settings.DUES_RATE_3000_5000
    elif salary_base <= 10000:
        return salary_base * settings.DUES_RATE_5000_10000
    else:
        return salary_base * settings.DUES_RATE_10000_PLUS


def create_monthly_budget(
    db: Session,
    member_id: int,
    year: int,
    month: int
) -> Optional[DuesBudget]:
    existing = db.query(DuesBudget).filter(
        DuesBudget.member_id == member_id,
        DuesBudget.year == year,
        DuesBudget.month == month
    ).first()
    
    if existing:
        return existing
    
    member = db.query(User).filter(User.id == member_id).first()
    if not member:
        return None
    
    if member.status not in [MemberStatus.ACTIVE_MEMBER, MemberStatus.PROBATIONARY]:
        return None
    
    monthly_amount = calculate_monthly_dues(member.salary_base)
    
    budget = DuesBudget(
        member_id=member_id,
        year=year,
        month=month,
        salary_base=member.salary_base,
        monthly_amount=monthly_amount,
        frozen_amount=monthly_amount,
        paid_amount=0,
        remaining_amount=monthly_amount
    )
    
    db.add(budget)
    db.commit()
    db.refresh(budget)
    
    create_dues_todo(db, member_id, year, month, monthly_amount)
    
    return budget


def create_dues_todo(
    db: Session,
    member_id: int,
    year: int,
    month: int,
    amount: float
):
    due_date = datetime(year, month, 25)
    
    create_todo(
        db=db,
        user_id=member_id,
        title=f"缴纳{year}年{month}月党费",
        description=f"本月应缴党费: {amount}元，请于本月25日前缴纳。",
        todo_type="dues",
        due_date=due_date,
        priority=2
    )


def batch_create_monthly_budgets(db: Session, year: int, month: int) -> int:
    active_members = db.query(User).filter(
        User.status.in_([MemberStatus.ACTIVE_MEMBER, MemberStatus.PROBATIONARY]),
        User.is_active == True
    ).all()
    
    created_count = 0
    for member in active_members:
        budget = create_monthly_budget(db, member.id, year, month)
        if budget:
            created_count += 1
    
    return created_count


def batch_create_yearly_budgets(db: Session, year: int) -> int:
    active_members = db.query(User).filter(
        User.status.in_([MemberStatus.ACTIVE_MEMBER, MemberStatus.PROBATIONARY]),
        User.is_active == True
    ).all()
    
    created_count = 0
    for member in active_members:
        for month in range(1, 13):
            budget = create_monthly_budget(db, member.id, year, month)
            if budget:
                created_count += 1
    
    return created_count


def create_yearly_budgets(db: Session, member_id: int, year: int):
    for month in range(1, 13):
        create_monthly_budget(db, member_id, year, month)


def get_budget_by_id(db: Session, budget_id: int) -> Optional[DuesBudget]:
    return db.query(DuesBudget).filter(DuesBudget.id == budget_id).first()


def get_budget_by_month(
    db: Session,
    member_id: int,
    year: int,
    month: int
) -> Optional[DuesBudget]:
    return db.query(DuesBudget).filter(
        DuesBudget.member_id == member_id,
        DuesBudget.year == year,
        DuesBudget.month == month
    ).first()


def get_budgets_by_year(db: Session, member_id: int, year: int) -> List[DuesBudget]:
    return db.query(DuesBudget).filter(
        DuesBudget.member_id == member_id,
        DuesBudget.year == year
    ).order_by(DuesBudget.month).all()


def check_overdue_budgets(db: Session):
    today = date.today()
    
    overdue_budgets = db.query(DuesBudget).filter(
        DuesBudget.remaining_amount > 0,
        DuesBudget.is_overdue == False,
        (DuesBudget.year < today.year) |
        ((DuesBudget.year == today.year) & (DuesBudget.month < today.month))
    ).all()
    
    for budget in overdue_budgets:
        budget.is_overdue = True
        if budget.year < today.year:
            overdue_days = (today - date(budget.year + 1, 1, 1)).days + 365
        else:
            overdue_days = (today - date(budget.year, budget.month + 1, 1)).days
        budget.overdue_days = max(0, overdue_days)
    
    db.commit()


def has_overdue_dues(db: Session, member_id: int) -> bool:
    check_overdue_budgets(db)
    
    overdue = db.query(DuesBudget).filter(
        DuesBudget.member_id == member_id,
        DuesBudget.is_overdue == True,
        DuesBudget.remaining_amount > 0
    ).first()
    
    return overdue is not None


def get_overdue_months(db: Session, member_id: int) -> List[DuesBudget]:
    check_overdue_budgets(db)
    
    return db.query(DuesBudget).filter(
        DuesBudget.member_id == member_id,
        DuesBudget.is_overdue == True,
        DuesBudget.remaining_amount > 0
    ).order_by(DuesBudget.year, DuesBudget.month).all()


def pay_dues(
    db: Session,
    member_id: int,
    year: int,
    month: int,
    amount: float,
    payment_method: str = "cash",
    payment_reference: Optional[str] = None,
    collector_id: Optional[int] = None
) -> Optional[DuesRecord]:
    budget = get_budget_by_month(db, member_id, year, month)
    
    if not budget:
        budget = create_monthly_budget(db, member_id, year, month)
        if not budget:
            return None
    
    if amount > budget.remaining_amount:
        return None
    
    record = DuesRecord(
        member_id=member_id,
        budget_id=budget.id,
        year=year,
        month=month,
        amount=amount,
        payment_method=payment_method,
        payment_reference=payment_reference,
        status=DuesStatus.PAID,
        paid_at=datetime.utcnow(),
        collector_id=collector_id
    )
    
    db.add(record)
    
    budget.paid_amount += amount
    budget.remaining_amount -= amount
    
    if budget.remaining_amount <= 0:
        budget.is_overdue = False
        budget.overdue_days = 0
        
        create_notification(
            db=db,
            user_id=member_id,
            title=f"党费缴纳确认 - {year}年{month}月",
            content=f"您{year}年{month}月的党费{amount}元已缴纳成功。",
            notification_type=NotificationType.DUES
        )
    
    db.commit()
    db.refresh(record)
    db.refresh(budget)
    
    return record


def pay_multiple_months(
    db: Session,
    member_id: int,
    payments: List[dict],
    payment_method: str = "cash",
    collector_id: Optional[int] = None
) -> List[DuesRecord]:
    records = []
    
    for payment in payments:
        record = pay_dues(
            db=db,
            member_id=member_id,
            year=payment["year"],
            month=payment["month"],
            amount=payment["amount"],
            payment_method=payment_method,
            collector_id=collector_id
        )
        if record:
            records.append(record)
    
    return records


def get_payment_records(db: Session, member_id: int, skip: int = 0, limit: int = 100):
    return db.query(DuesRecord).filter(
        DuesRecord.member_id == member_id
    ).order_by(DuesRecord.paid_at.desc()).offset(skip).limit(limit).all()


def get_total_dues_by_year(db: Session, member_id: int, year: int) -> dict:
    budgets = get_budgets_by_year(db, member_id, year)
    
    total_frozen = sum(b.frozen_amount for b in budgets)
    total_paid = sum(b.paid_amount for b in budgets)
    total_remaining = sum(b.remaining_amount for b in budgets)
    
    return {
        "year": year,
        "total_frozen": total_frozen,
        "total_paid": total_paid,
        "total_remaining": total_remaining,
        "budgets": budgets
    }


def update_member_salary(db: Session, member_id: int, new_salary: float):
    member = db.query(User).filter(User.id == member_id).first()
    if not member:
        return None
    
    member.salary_base = new_salary
    
    today = date.today()
    for month in range(today.month, 13):
        budget = get_budget_by_month(db, member_id, today.year, month)
        if budget:
            new_monthly = calculate_monthly_dues(new_salary)
            difference = new_monthly - budget.monthly_amount
            budget.monthly_amount = new_monthly
            budget.salary_base = new_salary
            budget.frozen_amount = new_monthly
            budget.remaining_amount = budget.frozen_amount - budget.paid_amount
    
    db.commit()
    db.refresh(member)
    
    return member
