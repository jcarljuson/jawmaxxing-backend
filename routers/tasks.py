from fastapi import APIRouter, Depends
from auth import get_current_user
from typing import List
from pydantic import BaseModel

router = APIRouter()

class TaskItem(BaseModel):
    id: int
    title: str
    subtitle: str
    is_completed: bool

# Mock database for tasks
user_tasks = {
    # email -> tasks list
}

def get_default_tasks():
    return [
        {"id": 1, "title": "Hydration Protocol", "subtitle": "3.5L PURIFIED WATER", "is_completed": False},
        {"id": 2, "title": "Skincare Routine", "subtitle": "VITAMIN C + SPF 50+", "is_completed": False},
        {"id": 3, "title": "Gua Sha Sculpting", "subtitle": "10MIN DRAINAGE", "is_completed": False},
        {"id": 4, "title": "Posture Correction", "subtitle": "3X RETRACTION", "is_completed": False},
    ]

@router.get("/")
def get_daily_protocol(current_user: dict = Depends(get_current_user)):
    email = current_user["email"]
    if email not in user_tasks:
        user_tasks[email] = get_default_tasks()
        
    return {
        "streak_days": 14,
        "estimated_ascension_months": 6,
        "tasks": user_tasks[email]
    }

@router.post("/{task_id}/toggle")
def toggle_task(task_id: int, current_user: dict = Depends(get_current_user)):
    email = current_user["email"]
    if email not in user_tasks:
         user_tasks[email] = get_default_tasks()
         
    for t in user_tasks[email]:
        if t["id"] == task_id:
            t["is_completed"] = not t["is_completed"]
            return {"success": True, "task": t}
            
    return {"success": False, "detail": "Task not found."}
