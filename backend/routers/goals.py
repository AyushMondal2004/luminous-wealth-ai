"""
Goals router — financial goal tracking with AI suggestions
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime

from models.database import get_db, Goal
from models.schemas import GoalCreate, GoalResponse

router = APIRouter()
DEMO_USER_ID = 1


def _to_response(goal: Goal) -> GoalResponse:
    pct = round((goal.saved_amount / goal.target_amount) * 100, 1) if goal.target_amount > 0 else 0
    return GoalResponse(
        id=goal.id,
        name=goal.name,
        target_amount=goal.target_amount,
        saved_amount=goal.saved_amount,
        deadline=goal.deadline,
        icon=goal.icon,
        color=goal.color,
        progress_percentage=min(100, pct)
    )


@router.get("/", response_model=List[GoalResponse])
def list_goals(db: Session = Depends(get_db)):
    goals = db.query(Goal).filter(Goal.user_id == DEMO_USER_ID).all()
    return [_to_response(g) for g in goals]


@router.post("/", response_model=GoalResponse, status_code=201)
def create_goal(data: GoalCreate, db: Session = Depends(get_db)):
    goal = Goal(
        user_id=DEMO_USER_ID,
        name=data.name,
        target_amount=data.target_amount,
        saved_amount=data.saved_amount,
        deadline=data.deadline,
        icon=data.icon,
        color=data.color
    )
    db.add(goal)
    db.commit()
    db.refresh(goal)
    return _to_response(goal)


@router.put("/{goal_id}", response_model=GoalResponse)
def update_goal(goal_id: int, data: GoalCreate, db: Session = Depends(get_db)):
    goal = db.query(Goal).filter(Goal.id == goal_id, Goal.user_id == DEMO_USER_ID).first()
    if not goal:
        raise HTTPException(status_code=404, detail="Goal not found")
    for key, value in data.dict(exclude_unset=True).items():
        setattr(goal, key, value)
    db.commit()
    db.refresh(goal)
    return _to_response(goal)


@router.patch("/{goal_id}/deposit")
def deposit_to_goal(goal_id: int, amount: float, db: Session = Depends(get_db)):
    goal = db.query(Goal).filter(Goal.id == goal_id, Goal.user_id == DEMO_USER_ID).first()
    if not goal:
        raise HTTPException(status_code=404, detail="Goal not found")
    goal.saved_amount = min(goal.target_amount, goal.saved_amount + amount)
    db.commit()
    return _to_response(goal)


@router.delete("/{goal_id}")
def delete_goal(goal_id: int, db: Session = Depends(get_db)):
    goal = db.query(Goal).filter(Goal.id == goal_id, Goal.user_id == DEMO_USER_ID).first()
    if not goal:
        raise HTTPException(status_code=404, detail="Goal not found")
    db.delete(goal)
    db.commit()
    return {"message": "Goal deleted"}