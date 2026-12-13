import os


# TODO: Get rid of global eagerly loaded Settings instance & remove this crutch
def setup_config():
    os.environ["BCR_DATABASE_URL"] = "postgresql+asyncpg://user:pass@localhost:5432/bcr_db"
    os.environ["BCR_GITHUB_APP_CLIENT_ID"] = "github-client-id"
    os.environ["BCR_GITHUB_APP_CLIENT_SECRET"] = "github-client-secret"
    os.environ["BCR_JWT_SECRET_KEY"] = "super_secret_" * 3
    os.environ["BCR_TELEGRAM_BOT_ID"] = "quux"
    os.environ["BCR_WEB_ROOT_URL"] = "https://web.example.com"
