import re
from pathlib import Path

from app.config import get_settings

settings = get_settings()

INSECURE_SECRET_MARKERS = (
    "dev-secret",
    "change-me",
    "changeme",
    "secret_key",
)


def validate_production_settings() -> None:
    """Fail fast when production is misconfigured."""
    if settings.environment.lower() != "production":
        return
    errors: list[str] = []
    if settings.debug:
        errors.append("DEBUG must be false")
    if "*" in settings.allowed_host_list:
        errors.append("ALLOWED_HOSTS must list explicit hosts")
    if not settings.cors_origin_list or any(
        origin == "*" or not origin.startswith("https://")
        for origin in settings.cors_origin_list
    ):
        errors.append("CORS_ORIGINS must list explicit HTTPS origins")
    if settings.jwt_algorithm != "HS256":
        errors.append("JWT_ALGORITHM must be HS256")
    key = settings.secret_key.strip()
    if len(key) < 32:
        errors.append("SECRET_KEY must be at least 32 characters")
    lower = key.lower()
    if any(marker in lower for marker in INSECURE_SECRET_MARKERS):
        errors.append("SECRET_KEY appears insecure")
    if not settings.gemini_api_key:
        errors.append("GEMINI_API_KEY is required")
    if errors:
        raise RuntimeError("Production configuration errors: " + "; ".join(errors))


def sanitize_filename(filename: str) -> str:
    """Prevent path traversal and unsafe upload names."""
    name = Path(filename).name
    name = re.sub(r"[^\w.\- ]", "_", name).strip()
    return name[:200] or "upload"


def safe_error_message(exc: Exception) -> str:
    """Avoid leaking internal details to clients in production."""
    if settings.debug:
        return str(exc)
    return "An internal error occurred. Please try again later."
