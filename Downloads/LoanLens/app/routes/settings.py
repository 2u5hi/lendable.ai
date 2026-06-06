from fastapi import APIRouter, Depends
from pydantic import BaseModel
from app.services import dynamo
from app.middleware.auth import get_current_user

router = APIRouter(prefix="/settings", tags=["settings"])


class SettingsBody(BaseModel):
    name: str = ""
    nmls_id: str = ""
    company: str = ""
    from_email: str = ""


@router.get("")
def get_settings(user_id: str = Depends(get_current_user)):
    return dynamo.get_user_settings(user_id)


@router.patch("", status_code=204)
def update_settings(body: SettingsBody, user_id: str = Depends(get_current_user)):
    dynamo.save_user_settings(user_id, body.model_dump())
