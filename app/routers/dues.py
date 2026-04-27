from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User, UserRole, MemberStatus
from app.schemas import DuesBudgetResponse, DuesPaymentCreate, DuesRecordResponse
from app.core.security import get_current_active_user, require_role
from app.services import (
    get_budget_by_month, get_budgets_by_year,
    has_overdue_dues, get_overdue_months,
    pay_dues, get_payment_records, get_total_dues_by_year,
    update_member_salary, create_monthly_budget, check_overdue_budgets,
    batch_create_monthly_budgets, batch_create_yearly_budgets
)

router = APIRouter()


@router.get("/budgets/my/{year}", response_model=list[DuesBudgetResponse])
def get_my_yearly_budgets(
    year: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    check_overdue_budgets(db)
    budgets = get_budgets_by_year(db, current_user.id, year)
    
    if not budgets:
        for month in range(1, 13):
            create_monthly_budget(db, current_user.id, year, month)
        budgets = get_budgets_by_year(db, current_user.id, year)
    
    return budgets


@router.get("/budgets/my/{year}/{month}", response_model=DuesBudgetResponse)
def get_my_monthly_budget(
    year: int,
    month: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    budget = get_budget_by_month(db, current_user.id, year, month)
    if not budget:
        budget = create_monthly_budget(db, current_user.id, year, month)
    
    if not budget:
        raise HTTPException(status_code=404, detail="党费预算不存在")
    
    return budget


@router.get("/overdue/my", response_model=list[DuesBudgetResponse])
def get_my_overdue_budgets(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    return get_overdue_months(db, current_user.id)


@router.get("/check-overdue")
def check_my_overdue_status(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    is_overdue = has_overdue_dues(db, current_user.id)
    overdue_count = len(get_overdue_months(db, current_user.id))
    
    return {
        "has_overdue": is_overdue,
        "overdue_count": overdue_count,
        "message": "存在欠费，禁止参加组织活动" if is_overdue else "无欠费，可正常参加组织活动"
    }


@router.post("/pay", response_model=DuesRecordResponse)
def pay_monthly_dues(
    payment_data: DuesPaymentCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    budget = get_budget_by_month(db, current_user.id, payment_data.year, payment_data.month)
    if not budget:
        budget = create_monthly_budget(db, current_user.id, payment_data.year, payment_data.month)
        if not budget:
            raise HTTPException(status_code=400, detail="无法创建党费预算")
    
    if payment_data.amount > budget.remaining_amount:
        raise HTTPException(
            status_code=400,
            detail=f"缴费金额超出剩余应缴金额，剩余金额: {budget.remaining_amount}"
        )
    
    record = pay_dues(
        db=db,
        member_id=current_user.id,
        year=payment_data.year,
        month=payment_data.month,
        amount=payment_data.amount,
        payment_method=payment_data.payment_method,
        payment_reference=payment_data.payment_reference
    )
    
    if not record:
        raise HTTPException(status_code=400, detail="缴费失败")
    
    return record


@router.get("/payments/my", response_model=list[DuesRecordResponse])
def get_my_payment_history(
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    return get_payment_records(db, current_user.id, skip, limit)


@router.get("/summary/{year}")
def get_yearly_summary(
    year: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    summary = get_total_dues_by_year(db, current_user.id, year)
    
    return {
        "year": summary["year"],
        "total_frozen": summary["total_frozen"],
        "total_paid": summary["total_paid"],
        "total_remaining": summary["total_remaining"],
        "budgets": [DuesBudgetResponse.model_validate(b) for b in summary["budgets"]]
    }


@router.put("/salary")
def update_salary(
    salary_data: dict,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    new_salary = salary_data.get("salary_base")
    if new_salary is None:
        raise HTTPException(status_code=400, detail="请提供工资基数")
    
    user = update_member_salary(db, current_user.id, new_salary)
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    
    return {"message": "工资基数更新成功", "salary_base": user.salary_base}


@router.post("/admin/batch-generate-monthly")
def admin_batch_generate_monthly(
    data: dict,
    current_user: User = Depends(require_role([UserRole.ADMIN, UserRole.SECRETARY])),
    db: Session = Depends(get_db)
):
    year = data.get("year")
    month = data.get("month")
    
    if not year or not month:
        raise HTTPException(status_code=400, detail="请提供年份和月份")
    
    count = batch_create_monthly_budgets(db, year, month)
    
    return {
        "message": "批量生成党费预算成功",
        "generated_count": count
    }


@router.post("/admin/batch-generate-yearly")
def admin_batch_generate_yearly(
    data: dict,
    current_user: User = Depends(require_role([UserRole.ADMIN])),
    db: Session = Depends(get_db)
):
    year = data.get("year")
    
    if not year:
        raise HTTPException(status_code=400, detail="请提供年份")
    
    count = batch_create_yearly_budgets(db, year)
    
    return {
        "message": "批量生成年度党费预算成功",
        "generated_count": count
    }


@router.get("/members/{member_id}/budgets/{year}", response_model=list[DuesBudgetResponse])
def get_member_budgets(
    member_id: int,
    year: int,
    current_user: User = Depends(require_role([UserRole.ADMIN, UserRole.SECRETARY])),
    db: Session = Depends(get_db)
):
    check_overdue_budgets(db)
    budgets = get_budgets_by_year(db, member_id, year)
    
    if not budgets:
        for month in range(1, 13):
            create_monthly_budget(db, member_id, year, month)
        budgets = get_budgets_by_year(db, member_id, year)
    
    return budgets


@router.post("/members/{member_id}/pay")
def admin_pay_dues(
    member_id: int,
    payment_data: DuesPaymentCreate,
    current_user: User = Depends(require_role([UserRole.ADMIN, UserRole.SECRETARY])),
    db: Session = Depends(get_db)
):
    budget = get_budget_by_month(db, member_id, payment_data.year, payment_data.month)
    if not budget:
        budget = create_monthly_budget(db, member_id, payment_data.year, payment_data.month)
        if not budget:
            raise HTTPException(status_code=400, detail="无法创建党费预算")
    
    if payment_data.amount > budget.remaining_amount:
        raise HTTPException(
            status_code=400,
            detail=f"缴费金额超出剩余应缴金额，剩余金额: {budget.remaining_amount}"
        )
    
    record = pay_dues(
        db=db,
        member_id=member_id,
        year=payment_data.year,
        month=payment_data.month,
        amount=payment_data.amount,
        payment_method=payment_data.payment_method,
        payment_reference=payment_data.payment_reference,
        collector_id=current_user.id
    )
    
    if not record:
        raise HTTPException(status_code=400, detail="缴费失败")
    
    return record
