from sqlalchemy import Boolean, Column, DateTime, Float, Integer, String, Text
from sqlalchemy.sql import func

from app.database import Base


class CalculationHistory(Base):

    __tablename__ = "calculation_history"

    id = Column(Integer, primary_key=True, index=True)

    project_id = Column(Integer, nullable=True)

    calculation_type = Column(String(100), default="cable_sizing")

    standard = Column(String(50), default="IEC")

    power_kw = Column(Float, nullable=False)

    voltage = Column(Float, nullable=False)

    power_factor = Column(Float, nullable=True)

    phase = Column(String(50), nullable=True)

    frequency_hz = Column(Float, nullable=True)

    length_m = Column(Float, nullable=True)

    current = Column(Float, nullable=False)

    cable_section = Column(Float, nullable=True)

    corrected_ampacity = Column(Float, nullable=True)

    breaker_rating = Column(Float, nullable=True)

    material = Column(String(50), nullable=True)

    insulation = Column(String(50), nullable=True)

    installation_method = Column(String(50), nullable=True)

    cable_type = Column(String(50), nullable=True)

    voltage_drop_percent = Column(Float, nullable=True)

    short_circuit_capacity_a = Column(Float, nullable=True)

    compliant = Column(Boolean, default=False)

    recommendations = Column(Text, nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )