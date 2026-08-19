"""Scenario routes."""
from datetime import datetime
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models import Scenario, User
from app.schemas.scenarios import ScenarioCreate, ScenarioPublic, ScenarioUpdate, ScenarioResult
from app.services.scenarios import simulate_scenario

router = APIRouter(prefix="/scenarios", tags=["scenarios"])


@router.get("", response_model=List[ScenarioPublic])
def list_scenarios(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return (
        db.query(Scenario)
        .filter(Scenario.user_id == user.id)
        .order_by(Scenario.created_at.desc())
        .all()
    )


@router.post("/simulate", response_model=ScenarioResult)
def simulate_only(payload: ScenarioCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return simulate_scenario(db, user.id, inputs=payload.inputs, horizon_days=payload.horizon_days)


@router.post("/save", response_model=ScenarioPublic)
def save_scenario(payload: ScenarioCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    results = simulate_scenario(db, user.id, inputs=payload.inputs, horizon_days=payload.horizon_days)
    s = Scenario(
        user_id=user.id,
        name=payload.name,
        description=payload.description,
        inputs=payload.inputs,
        results=results,
        horizon_days=payload.horizon_days,
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow(),
    )
    db.add(s)
    db.commit()
    db.refresh(s)
    return s


@router.get("/{scenario_id}", response_model=ScenarioPublic)
def get_scenario(scenario_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    s = db.query(Scenario).filter(Scenario.id == scenario_id, Scenario.user_id == user.id).first()
    if not s:
        raise HTTPException(404, "Scenario not found.")
    return s


@router.patch("/{scenario_id}", response_model=ScenarioPublic)
def update_scenario(scenario_id: int, payload: ScenarioUpdate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    s = db.query(Scenario).filter(Scenario.id == scenario_id, Scenario.user_id == user.id).first()
    if not s:
        raise HTTPException(404, "Scenario not found.")
    data = payload.model_dump(exclude_unset=True)
    for k, v in data.items():
        if v is not None and hasattr(s, k):
            setattr(s, k, v)
    if "inputs" in data:
        s.results = simulate_scenario(db, user.id, inputs=s.inputs, horizon_days=s.horizon_days)
    db.commit()
    db.refresh(s)
    return s


@router.delete("/{scenario_id}", status_code=204)
def delete_scenario(scenario_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    s = db.query(Scenario).filter(Scenario.id == scenario_id, Scenario.user_id == user.id).first()
    if not s:
        raise HTTPException(404, "Scenario not found.")
    db.delete(s)
    db.commit()
    return None
