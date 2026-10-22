"""OAuth 2.0 sign-in for the YouTube Data API."""
import os
from pathlib import Path

from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = ["https://www.googleapis.com/auth/youtube"]


def _path_from_env(name: str) -> Path:
    value = os.environ.get(name)
    if not value:
        raise RuntimeError(f"Set {name} (see .env.example)")
    return Path(value).expanduser()


def sign_in() -> Credentials:
    """Open the browser sign-in, save the token, return credentials."""
    client_path = _path_from_env("GOOGLE_CLIENT_SECRET_PATH")
    token_path = _path_from_env("GOOGLE_TOKEN_PATH")

    flow = InstalledAppFlow.from_client_secrets_file(str(client_path), SCOPES)
    creds = flow.run_local_server(port=0)

    token_path.parent.mkdir(parents=True, exist_ok=True)
    token_path.write_text(creds.to_json())
    os.chmod(token_path, 0o600)  # owner-only read/write
    return creds