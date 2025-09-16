from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Table, Date, Boolean, Float
from sqlalchemy.orm import relationship
from .database import Base

from datetime import datetime


# ====================================================
# Association table for Many-to-Many between Users and Roles
# ====================================================
user_roles = Table(
    "user_roles", Base.metadata,
    Column("user_id", Integer, ForeignKey("users.id")),
    Column("role_id", Integer, ForeignKey("roles.id"))
)

# ====================================================
# User & Role
# ====================================================
class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True)
    email = Column(String, unique=True, index=True)
    hashed_password = Column(String)
    name = Column(String, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    roles = relationship("Role", secondary=user_roles, back_populates="users")
    attendance = relationship("Attendance", back_populates="user")


class Role(Base):
    __tablename__ = "roles"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True)

    # Relationships
    users = relationship("User", secondary=user_roles, back_populates="roles")

# ====================================================
# Employee
# ====================================================
class EmployeeDB(Base):
    __tablename__ = "employees"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, unique=True, index=True)
    employee_code = Column(String, unique=True, index=True)
    first_name = Column(String)
    last_name = Column(String)
    email = Column(String, unique=True)
    phone_number = Column(String)
    department_id = Column(Integer)
    role = Column(String)
    date_of_joining = Column(Date)
    salary = Column(Integer)
    is_active = Column(Boolean, default=True)
    created_at = Column(Date)
    locations = relationship("Location", back_populates="employee")


    # Relationships
    payrolls = relationship("Payroll", back_populates="employee")

# ====================================================
# Attendance
# ====================================================
class Attendance(Base):
    __tablename__ = "attendance"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True)
    date = Column(Date, default=datetime.utcnow)
    check_in = Column(DateTime, nullable=True)
    check_out = Column(DateTime, nullable=True)

    # Relationships
    user = relationship("User", back_populates="attendance")

# ====================================================
# Holiday
# ====================================================
class Holiday(Base):
    __tablename__ = "holidays"

    id = Column(Integer, primary_key=True, index=True)
    date = Column(Date, unique=True, nullable=False)
    name = Column(String, nullable=False)

# ====================================================
# Payroll
# ====================================================
class Payroll(Base):
    __tablename__ = "payroll"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    employee_id = Column(Integer, ForeignKey("employees.id"), index=True, nullable=False)
    period_start = Column(Date)
    period_end = Column(Date)
    basic_salary = Column(Float)
    allowances = Column(Float)
    deductions = Column(Float)
    absent_deduction = Column(Float)
    total_deductions = Column(Float)
    absent_days = Column(Integer, default=0)
    net_salary = Column(Float)
    generated_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    employee = relationship("EmployeeDB", back_populates="payrolls")

# ====================================================
# Audit Log
# ====================================================
class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    action = Column(String)
    user_id = Column(Integer)  # keep integer if it references User.id
    payroll_id = Column(Integer, nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow)


    
from sqlalchemy import Column, Integer, Float, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from .database import Base


class Location(Base):
    __tablename__ = "locations"

    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(Integer, ForeignKey("employees.id"))
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    accuracy = Column(Float, nullable=True)   # optional
    source = Column(String, nullable=True)    # e.g., GPS/WiFi/Network
    timestamp = Column(DateTime, default=datetime.utcnow)

    # Corrected relation
    employee = relationship("EmployeeDB", back_populates="locations")

