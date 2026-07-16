from fastapi import FastAPI, HTTPException, status, Depends
from pydantic import BaseModel, EmailStr
from typing import List
from sqlalchemy import create_engine, Column, Integer, String, ForeignKey, distinct
from sqlalchemy.orm import declarative_base, sessionmaker, Session, relationship

DATABASE_URL = "mysql+pymysql://root:Dnam14012006!@localhost:3306/school_db"

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class Course(Base):
    __tablename__ = "courses"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    status = Column(String(50), nullable=False)
    enrollments = relationship("Enrollment", back_populates="course")

class Student(Base):
    __tablename__ = "students"
    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(255), nullable=False)
    email = Column(String(255), unique=True, nullable=False)
    status = Column(String(50), nullable=False)
    enrollments = relationship("Enrollment", back_populates="student")

class Enrollment(Base):
    __tablename__ = "enrollments"
    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False)
    course_id = Column(Integer, ForeignKey("courses.id"), nullable=False)
    status = Column(String(50), nullable=False)
    student = relationship("Student", back_populates="enrollments")
    course = relationship("Course", back_populates="enrollments")

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Course Management System")

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

class StudentOut(BaseModel):
    id: int
    full_name: str
    email: EmailStr

    class Config:
        from_attributes = True

class CourseStudentsResponse(BaseModel):
    course_id: int
    course_name: str
    total_students: int
    students: List[StudentOut]

@app.get("/courses/{course_id}/students", response_model=CourseStudentsResponse)
def get_students_by_course(course_id: int, db: Session = Depends(get_db)):
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Khóa học không tồn tại."
        )

    students_query = (
        db.query(Student)
        .join(Enrollment, Student.id == Enrollment.student_id)
        .filter(Enrollment.course_id == course_id)
        .filter(Enrollment.status.in_(["STUDYING", "COMPLETED"]))
        .filter(Student.status == "ACTIVE")
        .distinct()
        .order_by(Student.full_name.asc())
        .all()
    )

    return CourseStudentsResponse(
        course_id=course.id,
        course_name=course.name,
        total_students=len(students_query),
        students=students_query
    )