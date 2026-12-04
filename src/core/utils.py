from core.config import settings


def generate_github_login_redirect_uri():
    return f"{settings.web_root_url}/api/v1/auth/login_via_github"
