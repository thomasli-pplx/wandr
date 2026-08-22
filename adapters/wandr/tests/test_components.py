import sys
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

CORE_DIR = Path(__file__).parents[1] / "src" / "wandr" / "origin" / "wandr_core"
sys.path.insert(0, str(CORE_DIR))

from src import components  # noqa: E402


TLS_ERROR = "Page.goto: net::ERR_CERT_AUTHORITY_INVALID at https://www.nvr.navy.mil/"
URL = "https://www.nvr.navy.mil/"


class BrowserFetchTest(unittest.IsolatedAsyncioTestCase):
    async def test_tls_failure_is_terminal_without_resetting_or_retrying_browser(self) -> None:
        page = AsyncMock()
        page.goto.side_effect = RuntimeError(TLS_ERROR)
        client = AsyncMock()
        client.page.return_value = page

        with patch.object(
            components,
            "resolve_public_http_url",
            new=AsyncMock(return_value=("www.nvr.navy.mil", [])),
        ):
            result = await components._browser_fetch_once(
                client,
                {"url": URL},
                {"java_script_enabled": True},
            )

        self.assertEqual(
            {"fetch_ok": False, "fetch_error": "tls_certificate"},
            result,
        )
        page.goto.assert_awaited_once()
        client.reset_browser.assert_not_awaited()

    def test_tls_error_detection_does_not_classify_connection_resets_as_tls(self) -> None:
        self.assertTrue(components._is_tls_error(RuntimeError(TLS_ERROR)))
        self.assertFalse(components._is_tls_error(RuntimeError("net::ERR_CONNECTION_RESET")))
