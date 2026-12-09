import logging

from typing import Annotated

from fastapi import APIRouter, HTTPException, status, Response, Request, Query
from fastapi.responses import RedirectResponse

from api.deps.auth import RequireUserDep, LoginFlow, TelegramLoginFlowDep, GitHubLoginFlowDep
from api.shared import SESSION_TOKEN_COOKIE_NAME
from core.config import settings
from schemas.auth import LoginViaTelegramRequest, LoginViaGitHubRequest
from schemas.user import UserRead

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["auth"])


@router.get("/me")
async def me(current_user: RequireUserDep):
    return current_user


async def _generic_login_handler(
    login_flow: LoginFlow,
    raw_credentials,
    request: Request,
    response: Response,
):
    user, parsed_creds = await login_flow.get_existing_user(raw_credentials)
    if parsed_creds is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"{login_flow.get_credentials_name()} is either expired or invalid",
        )
    if user is None:
        if not settings.new_registrations_allowed:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="New user registrations are not allowed at the moment",
            )
        user = await login_flow.register_new_user(
            parsed_creds, request.headers.get("x-forwarded-for")
        )
    # TODO: Update existing user attributes
    session_token, token_lifespan = await login_flow.create_user_session_token(user)
    response.set_cookie(
        key=SESSION_TOKEN_COOKIE_NAME,
        value=session_token,
        httponly=True,
        secure=True,
        samesite="lax",
        max_age=token_lifespan,
    )
    return user


@router.post("/login_via_telegram", response_model=UserRead)
async def login_via_telegram(
    login_request: LoginViaTelegramRequest,
    tg_login_flow: TelegramLoginFlowDep,
    request: Request,
    response: Response,
):
    return await _generic_login_handler(tg_login_flow, login_request.id_token, request, response)


@router.get("/login_via_github")
async def login_via_github(
    login_request: Annotated[LoginViaGitHubRequest, Query()],
    github_login_flow: GitHubLoginFlowDep,
    request: Request,
):
    response = RedirectResponse(f"{settings.web_root_url}/login", status_code=status.HTTP_302_FOUND)
    await _generic_login_handler(github_login_flow, login_request.code, request, response)
    return response


@router.post("/logout")
async def logout(response: Response):
    response.delete_cookie(
        key=SESSION_TOKEN_COOKIE_NAME,
        httponly=True,
        secure=True,
        samesite="lax",
    )
    response.status_code = status.HTTP_204_NO_CONTENT
