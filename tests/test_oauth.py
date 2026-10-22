#PYTHONPATH=src python3 -m pytest tests/test_oauth.py -v
import pytest
from unittest.mock import patch

from google.auth.exceptions import RefreshError

from youtube_mcp import oauth


def test_not_signed_in_raises_reauth(tmp_path, monkeypatch):
    monkeypatch.setenv("GOOGLE_TOKEN_PATH", str(tmp_path / "missing.json"))
    with pytest.raises(oauth.ReauthRequired):
        oauth.get_credentials()


def test_dead_refresh_token_raises_reauth(tmp_path, monkeypatch):
    token_file = tmp_path / "token.json"
    token_file.write_text("{}")
    monkeypatch.setenv("GOOGLE_TOKEN_PATH", str(token_file))

    class FakeCreds:
        valid = False
        expired = True
        refresh_token = "fake"

        def refresh(self, request):
            raise RefreshError("token expired")

    with patch.object(
        oauth.Credentials, "from_authorized_user_file", return_value=FakeCreds()
    ):
        with pytest.raises(oauth.ReauthRequired):
            oauth.get_credentials()