from sqlalchemy.orm import Session
from sqlalchemy import extract
from datetime import date, datetime
from fastapi import HTTPException, status
from calendar import monthrange 
from .models import Attendance, Holiday 
from . import schema, models


# Check-In
def check_in(db: Session, user_id: int):
    today = date.today()
    record = db.query(Attendance).filter(
        Attendance.user_id == user_id, 
        Attendance.date == today
    ).first()
    
    if record:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="You have already checked in today."
        )

    new_att = Attendance(user_id=user_id, date=today, check_in=datetime.now())
    db.add(new_att)
    db.commit()
    db.refresh(new_att)
    return new_att

# Check-Out
def check_out(db: Session, user_id: int):
    today = date.today()
    record = db.query(Attendance).filter(
        Attendance.user_id == user_id, 
        Attendance.date == today
    ).first()
    
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No check-in record found for today."
        )

    if record.check_out:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="You have already checked out today."
        )

    record.check_out = datetime.now()
    db.commit()
    db.refresh(record)
    return record

# Manual Correction (Admin)
def manual_update(db: Session, user_id: int, day: date, check_in_dt: datetime, check_out_dt: datetime):
    existing_record = db.query(Attendance).filter(
        Attendance.user_id == user_id,
        Attendance.date == day
    ).first()

    if existing_record:
        existing_record.check_in = check_in_dt
        existing_record.check_out = check_out_dt
        db.commit()
        db.refresh(existing_record)
        return existing_record
    else:
        new_record = Attendance(
            user_id=user_id, 
            date=day, 
            check_in=check_in_dt, 
            check_out=check_out_dt
        )
        db.add(new_record)
        db.commit()
        db.refresh(new_record)
        return new_record

# Daily Report
def daily_report(db: Session, day: date):
    holiday = db.query(Holiday).filter(Holiday.date == day).first()
    if holiday:
        return schema.HolidayCreate(date=holiday.date, name=holiday.name)
    
    rows = db.query(Attendance).filter(Attendance.date == day).all()
    return rows

# Add Holiday
def create_holiday(db: Session, holiday: schema.HolidayCreate):
    db_holiday = Holiday(date=holiday.date, name=holiday.name)
    db.add(db_holiday)
    db.commit()
    db.refresh(db_holiday)
    return db_holiday

# Delete Holiday
def delete_holiday(db: Session, holiday: schema.HolidayDelete):
    db_holiday = db.query(Holiday).filter(
        Holiday.date == holiday.date
    ).first()

    if not db_holiday:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail="Holiday not found"
        )

    db.delete(db_holiday)
    db.commit()
    
    return db_holiday

# Monthly Summary Report
def get_monthly_summary(db: Session, user_id: int, year: int, month: int):
    present_dates = db.query(Attendance.date).filter(
        Attendance.user_id == user_id,
        extract('year', Attendance.date) == year,
        extract('month', Attendance.date) == month
    ).all()

    holiday_dates = db.query(Holiday.date).filter(
        extract('year', Holiday.date) == year,
        extract('month', Holiday.date) == month
    ).all()
    
    present_dates_set = {d[0] for d in present_dates}
    holiday_dates_set = {h[0] for h in holiday_dates}
    
    _, total_days = monthrange(year, month)
    
    present_days_count = len(present_dates_set)
    holidays_count = len(holiday_dates_set)

    total_days_in_month_set = {date(year, month, day) for day in range(1, total_days + 1)}
    
    absent_days_count = len(total_days_in_month_set - present_dates_set - holiday_dates_set)
    
    return schema.AttendanceSummary(
        total_days=total_days,
        present_days=present_days_count,
        absent_days=absent_days_count,
        holidays=holidays_count
    )

def create_payroll(db: Session, p: schema.PayrollCreate):
    
    working_days = 30
    allowances = (p.basic_salary * p.allowances_percent) / 100
    deductions = (p.basic_salary * p.deductions_percent) / 100
    absent_deduction = (p.basic_salary / working_days) * p.absent_days
    total_deductions = deductions + absent_deduction
    net_salary = p.basic_salary + allowances - total_deductions

    payroll = models.Payroll(
        employee_id=p.employee_id,
        period_start=p.period_start,
        period_end=p.period_end,
        basic_salary=p.basic_salary,
        allowances=allowances,
        deductions=deductions,
        absent_deduction=absent_deduction,
        total_deductions=total_deductions,
        absent_days=p.absent_days,
        net_salary=net_salary,
        generated_at=datetime.utcnow()
    )
    db.add(payroll)
    db.commit()
    db.refresh(payroll)

    # Audit log
    db.add(models.AuditLog(action="generate_payroll", user_id=str(p.employee_id), payroll_id=payroll.id, timestamp=datetime.utcnow()))
    db.commit()
    return payroll

def get_payroll_for_employee(db: Session, employee_id: int, start, end):
    return db.query(models.Payroll).filter(
        models.Payroll.employee_id == employee_id,
        models.Payroll.period_start == start,
        models.Payroll.period_end == end,
    ).first()

def get_latest_payroll(db: Session, employee_id: int):
    return db.query(models.Payroll).filter(models.Payroll.employee_id == employee_id).order_by(models.Payroll.generated_at.desc()).first()

def list_payrolls_for_period(db: Session, start, end):
    return db.query(models.Payroll).filter(models.Payroll.period_start >= start, models.Payroll.period_end <= end).all()

from sqlalchemy.orm import Session
from datetime import datetime
from . import models, schema

# location crud
def create_location(db: Session, employee_id: int, loc: schema.LocationCreate):
    """Save a new location for an employee"""
    db_loc = models.Location(
        employee_id=employee_id,
        latitude=loc.latitude,
        longitude=loc.longitude,
        timestamp=loc.timestamp or datetime.utcnow()
    )
    db.add(db_loc)
    db.commit()
    db.refresh(db_loc)
    return db_loc


def get_latest_location(db: Session, employee_id: int):
    """Get the most recent location of an employee"""
    return (
        db.query(models.Location)
        .filter(models.Location.employee_id == employee_id)
        .order_by(models.Location.timestamp.desc())
        .first()
    )

