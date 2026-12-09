from fastapi import APIRouter

from core.config import settings
from core.utils import generate_github_login_redirect_uri

router = APIRouter(prefix="/config", tags=["config"])


@router.get("")
async def main():
    return {
        "telegram_bot_id": settings.telegram_bot_id,
        "github_authorize_url": f"https://github.com/login/oauth/authorize?client_id={settings.github_app_client_id}&redirect_uri={generate_github_login_redirect_uri()}",
    }
