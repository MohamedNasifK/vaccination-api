from datetime import date

from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel
from sqlalchemy import create_engine, Column, Integer, String, Date, ForeignKey
from sqlalchemy.orm import declarative_base, sessionmaker, Session, relationship

# ---------- Database setup ----------
DATABASE_URL = "sqlite:///./vaccination.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autoflush=False)
Base = declarative_base()


# ---------- Tables ----------
class PatientDB(Base):
    __tablename__ = "patients"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    age_months = Column(Integer, nullable=False)

    vaccinations = relationship(
        "VaccinationDB", back_populates="patient", cascade="all, delete-orphan"
    )


class VaccinationDB(Base):
    __tablename__ = "vaccinations"

    id = Column(Integer, primary_key=True, index=True)
    vaccine_name = Column(String, nullable=False)
    date_given = Column(Date, nullable=False)
    patient_id = Column(Integer, ForeignKey("patients.id"), nullable=False)

    patient = relationship("PatientDB", back_populates="vaccinations")


Base.metadata.create_all(bind=engine)


# ---------- Data shapes (Pydantic) ----------
class PatientIn(BaseModel):
    name: str
    age_months: int


class PatientOut(PatientIn):
    id: int
    model_config = {"from_attributes": True}


class VaccinationIn(BaseModel):
    vaccine_name: str
    date_given: date


class VaccinationOut(VaccinationIn):
    id: int
    patient_id: int
    model_config = {"from_attributes": True}


# ---------- Database session for each request ----------
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ---------- API ----------
app = FastAPI()


@app.get("/")
def home():
    return {"message": "Vaccination API is running"}


# ----- Patients -----
@app.get("/patients", response_model=list[PatientOut])
def get_patients(db: Session = Depends(get_db)):
    return db.query(PatientDB).all()


@app.get("/patients/{patient_id}", response_model=PatientOut)
def get_patient(patient_id: int, db: Session = Depends(get_db)):
    patient = db.get(PatientDB, patient_id)
    if patient is None:
        raise HTTPException(status_code=404, detail="Patient not found")
    return patient


@app.post("/patients", response_model=PatientOut, status_code=201)
def add_patient(data: PatientIn, db: Session = Depends(get_db)):
    patient = PatientDB(name=data.name, age_months=data.age_months)
    db.add(patient)
    db.commit()
    db.refresh(patient)
    return patient


@app.put("/patients/{patient_id}", response_model=PatientOut)
def update_patient(patient_id: int, data: PatientIn, db: Session = Depends(get_db)):
    patient = db.get(PatientDB, patient_id)
    if patient is None:
        raise HTTPException(status_code=404, detail="Patient not found")
    patient.name = data.name
    patient.age_months = data.age_months
    db.commit()
    db.refresh(patient)
    return patient


@app.delete("/patients/{patient_id}")
def delete_patient(patient_id: int, db: Session = Depends(get_db)):
    patient = db.get(PatientDB, patient_id)
    if patient is None:
        raise HTTPException(status_code=404, detail="Patient not found")
    db.delete(patient)
    db.commit()
    return {"message": "Patient deleted"}


# ----- Vaccinations -----
@app.post(
    "/patients/{patient_id}/vaccinations",
    response_model=VaccinationOut,
    status_code=201,
)
def add_vaccination(
    patient_id: int, data: VaccinationIn, db: Session = Depends(get_db)
):
    patient = db.get(PatientDB, patient_id)
    if patient is None:
        raise HTTPException(status_code=404, detail="Patient not found")
    vaccination = VaccinationDB(
        vaccine_name=data.vaccine_name,
        date_given=data.date_given,
        patient_id=patient_id,
    )
    db.add(vaccination)
    db.commit()
    db.refresh(vaccination)
    return vaccination


@app.get(
    "/patients/{patient_id}/vaccinations",
    response_model=list[VaccinationOut],
)
def get_vaccinations(patient_id: int, db: Session = Depends(get_db)):
    patient = db.get(PatientDB, patient_id)
    if patient is None:
        raise HTTPException(status_code=404, detail="Patient not found")
    return patient.vaccinations