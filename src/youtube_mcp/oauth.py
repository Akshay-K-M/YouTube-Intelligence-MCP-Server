"""OAuth 2.0 sign-in for the YouTube Data API."""
import os
from pathlib import Path

from google.auth.exceptions import RefreshError
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = ["https://www.googleapis.com/auth/youtube"]


class ReauthRequired(Exception):
    """The user must sign in again."""


def _path_from_env(name: str) -> Path:
    value = os.environ.get(name)
    if not value:
        raise RuntimeError(f"Set {name} (see .env.example)")
    return Path(value).expanduser()


def _save_token(token_path: Path, creds: Credentials) -> None:
    token_path.parent.mkdir(parents=True, exist_ok=True)
    token_path.write_text(creds.to_json())
    os.chmod(token_path, 0o600)  # owner-only read/write


def sign_in() -> Credentials:
    """Open the browser sign-in, save the token, return credentials."""
    client_path = _path_from_env("GOOGLE_CLIENT_SECRET_PATH")
    token_path = _path_from_env("GOOGLE_TOKEN_PATH")

    flow = InstalledAppFlow.from_client_secrets_file(str(client_path), SCOPES)
    creds = flow.run_local_server(port=0)
    _save_token(token_path, creds)
    return creds


def get_credentials() -> Credentials:
    """Load the saved token, refreshing it if needed."""
    token_path = _path_from_env("GOOGLE_TOKEN_PATH")
    if not token_path.exists():
        raise ReauthRequired("Not signed in yet.")

    creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)
    if creds.valid:
        return creds

    if creds.expired and creds.refresh_token:
        try:
            creds.refresh(Request())
        except RefreshError as e:
            raise ReauthRequired("Token expired or revoked. Sign in again.") from e
        _save_token(token_path, creds)
        return creds

    raise ReauthRequired("Token is not usable. Sign in again.")