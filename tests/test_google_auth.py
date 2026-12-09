import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from google.auth.exceptions import RefreshError
from google.oauth2.credentials import Credentials
from pydantic import SecretStr

from app.core.config import settings
from app.core.google_auth import InstalledAppFlow, _get_credentials


class GoogleAuthTests(TestCase):
    def setUp(self):
        directory = self.enterContext(TemporaryDirectory())
        self.token_path = Path(directory) / "token.json"
        self.enterContext(patch.multiple(
            settings,
            GOOGLE_CLIENT_ID="client-for-tests",
            GOOGLE_CLIENT_SECRET=SecretStr("secret-for-tests"),
            GOOGLE_TOKEN_PATH=str(self.token_path),
            GMAIL_SCOPES=["scope-for-tests"],
        ))
        self.cached = {
            "token": "access-for-tests",
            "refresh_token": "refresh-for-tests",
            "expiry": "2099-01-01T00:00:00Z",
            "client_id": "client-for-tests",
            "client_secret": "previous-secret",
            "scopes": ["scope-for-tests"],
        }

    def test_authorizes_with_environment_and_reuses_token(self):
        creds = Credentials.from_authorized_user_info(self.cached)
        with patch.object(InstalledAppFlow, "run_local_server", autospec=True, return_value=creds) as browser:
            _get_credentials()
            flow = browser.call_args.args[0]
            self.assertEqual(flow.client_config["client_id"], "client-for-tests")
            self.assertEqual(flow.client_config["client_secret"], "secret-for-tests")
            self.assertNotIn("client_secret", json.loads(self.token_path.read_text()))
            self.assertEqual(_get_credentials().token, "access-for-tests")
            browser.assert_called_once()

    def test_refresh_uses_current_secret_with_legacy_token(self):
        self.token_path.write_text(json.dumps(dict(self.cached, expiry="2000-01-01T00:00:00Z")))
        with patch.object(Credentials, "refresh", autospec=True) as refresh:
            creds = _get_credentials()
        refresh.assert_called_once()
        self.assertEqual(creds.client_secret, "secret-for-tests")
        self.assertNotIn("client_secret", json.loads(self.token_path.read_text()))

    def test_other_clients_token_requires_authorization(self):
        self.token_path.write_text(json.dumps(dict(self.cached, client_id="other-client")))
        creds = Credentials.from_authorized_user_info(self.cached)
        with patch.object(InstalledAppFlow, "run_local_server", return_value=creds) as browser:
            _get_credentials()
        browser.assert_called_once_with(port=0)

    def test_rejected_refresh_token_opens_consent(self):
        self.token_path.write_text(json.dumps(dict(self.cached, expiry="2000-01-01T00:00:00Z")))
        error = RefreshError("Token revoked", {"error": "invalid_grant"})
        replacement = Credentials.from_authorized_user_info(dict(self.cached, token="replacement"))
        with (
            patch.object(Credentials, "refresh", side_effect=error),
            patch.object(InstalledAppFlow, "run_local_server", return_value=replacement) as browser,
        ):
            self.assertEqual(_get_credentials().token, "replacement")
        browser.assert_called_once_with(port=0)
        self.assertEqual(json.loads(self.token_path.read_text())["token"], "replacement")

    def test_rejected_client_identifies_settings_and_preserves_cache(self):
        original = json.dumps(dict(self.cached, expiry="2000-01-01T00:00:00Z"))
        self.token_path.write_text(original)
        error = RefreshError("Unauthorized", {"error": "invalid_client"})
        with (
            patch.object(Credentials, "refresh", side_effect=error),
            patch.object(InstalledAppFlow, "run_local_server") as browser,
            self.assertRaisesRegex(ValueError, "invalid_client.*GOOGLE_CLIENT_ID.*GOOGLE_CLIENT_SECRET"),
        ):
            _get_credentials()
        browser.assert_not_called()
        self.assertEqual(self.token_path.read_text(), original)

    def test_missing_client_settings_fail_only_when_google_is_used(self):
        with patch.object(settings, "GOOGLE_CLIENT_SECRET", SecretStr("")):
            with self.assertRaisesRegex(ValueError, "GOOGLE_CLIENT_ID y GOOGLE_CLIENT_SECRET"):
                _get_credentials()
