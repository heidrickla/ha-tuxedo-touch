"""Fixtures for the Home Assistant layer tests.

These need Home Assistant, which needs Python 3.14 and a POSIX host: the
pytest plugin imports homeassistant.runner, which imports fcntl, so on
Windows collection fails before a test runs. They run in the GitHub Tests
workflow and on Linux (README, Development). The conftest
lives in its own directory so its autouse fixture does not attach itself to
the pure-logic suite one level up, which loads api.py by path and needs no
Home Assistant.
"""

import asyncio
from unittest.mock import patch

import pytest

pytest.importorskip("pytest_homeassistant_custom_component")

from homeassistant.const import (
    CONF_CODE,
    CONF_HOST,
    CONF_PASSWORD,
    CONF_PORT,
    CONF_USERNAME,
)
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.tuxedo_touch.api import TuxedoStatus, TuxedoTouchError
from custom_components.tuxedo_touch.const import (
    CONF_ADVANCED,
    CONF_MAC,
    CONF_PARTITION,
    CONF_TUXWEB_TOKEN,
    CONF_USE_HTTPS,
    DOMAIN,
)
from tests.fake_panel import TUXWEB_TOKEN, FakePanel

HOST = "203.0.113.60"
PORT = 443
MAC = "aa:bb:cc:dd:ee:ff"

ENTRY_DATA = {
    CONF_HOST: HOST,
    CONF_PORT: PORT,
    CONF_USE_HTTPS: True,
    CONF_USERNAME: "installer",
    CONF_PASSWORD: "secret",
    CONF_CODE: "1234",
    CONF_PARTITION: 1,
}


def setup_form(data):
    """Flat entry data as a setup form takes it: the address and the web login
    on top, everything else in the collapsed Advanced section."""
    top = (CONF_HOST, CONF_USERNAME, CONF_PASSWORD)
    return {
        **{k: v for k, v in data.items() if k in top},
        CONF_ADVANCED: {k: v for k, v in data.items() if k not in top},
    }


STATUS = "custom_components.tuxedo_touch.api.TuxedoTouchClient.get_status"
PUSH_RUN = "custom_components.tuxedo_touch.push.TuxedoPushStream.async_run"
PROBE = "custom_components.tuxedo_touch.api.TuxedoTouchClient.async_probe_capabilities"


@pytest.fixture(autouse=True)
async def enable_event_loop_debug() -> None:
    """The plugin's loop checks without the call stack every future would record.

    set_debug switches on the checks for callbacks on the wrong thread. get_debug is
    what each new future and task asks before it walks the stack, a third of a run.
    """
    loop = asyncio.get_running_loop()
    loop.set_debug(True)
    loop.get_debug = lambda: False  # type: ignore[method-assign]


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Required for Home Assistant to load a custom component in tests."""
    return


async def _idle_stream(self):
    """A stream task that connects to nothing and waits to be cancelled."""
    await asyncio.Event().wait()


@pytest.fixture(autouse=True)
def no_panel_behind_the_fixtures(request):
    """Nothing in these tests may dial the address in ENTRY_DATA.

    Setting an entry up starts three things that talk to a panel: the
    capability probe, the poll and the push stream. Every test that wants
    one patches it; this is what is underneath, so a path nobody patched
    fails here rather than opening a socket to whatever is at that address
    on the machine running the suite. The probe answers "stock", which is
    what every entry in ENTRY_DATA is: a test about tuxweb brings the fake.

    A test that brings its own `fake_panel`, `fake_tuxweb`, `tls_tuxweb` or `tls_stock`
    is opted out - it has a real server on 127.0.0.1 and wants the real
    client to reach it.
    """
    if {"fake_panel", "fake_tuxweb", "tls_tuxweb", "tls_stock"} & set(
        request.fixturenames
    ):
        yield
        return
    with (
        patch(PROBE, return_value=False),
        patch(STATUS, side_effect=TuxedoTouchError("no panel in this test")),
        patch(PUSH_RUN, _idle_stream),
    ):
        yield


@pytest.fixture
async def fake_panel(socket_enabled):
    """A panel on 127.0.0.1 speaking the real wire format. See fake_panel.py.

    socket_enabled because pytest-homeassistant-custom-component blocks
    socket creation for every test; the connect() guard that stays in place
    alongside it allows only 127.0.0.1, which is where this panel listens.
    """
    panel = FakePanel()
    await panel.start()
    yield panel
    await panel.close()


@pytest.fixture
async def fake_tuxweb(socket_enabled):
    """The same server as a panel running tuxweb: token-gated, no login."""
    panel = FakePanel(tuxweb=True)
    await panel.start()
    yield panel
    await panel.close()


@pytest.fixture
def tuxweb_entry(fake_tuxweb):
    """An entry pointing at the fake tuxweb, carrying its token."""
    return MockConfigEntry(
        domain=DOMAIN,
        title="Tuxedo Touch (127.0.0.1)",
        unique_id=f"127.0.0.1:{fake_tuxweb.port}:1",
        data={
            CONF_HOST: "127.0.0.1",
            CONF_PORT: fake_tuxweb.port,
            CONF_USE_HTTPS: False,
            CONF_USERNAME: fake_tuxweb.username,
            CONF_PASSWORD: fake_tuxweb.password,
            CONF_CODE: "1234",
            CONF_PARTITION: 1,
            CONF_TUXWEB_TOKEN: TUXWEB_TOKEN,
        },
    )


@pytest.fixture
def panel_entry(fake_panel):
    """An entry pointing at the fake panel, plain HTTP."""
    return MockConfigEntry(
        domain=DOMAIN,
        title="Tuxedo Touch (127.0.0.1)",
        unique_id=f"127.0.0.1:{fake_panel.port}:1",
        data={
            CONF_HOST: "127.0.0.1",
            CONF_PORT: fake_panel.port,
            CONF_USE_HTTPS: False,
            CONF_USERNAME: fake_panel.username,
            CONF_PASSWORD: fake_panel.password,
            CONF_CODE: "1234",
            CONF_PARTITION: 1,
        },
    )


@pytest.fixture
def config_entry():
    return MockConfigEntry(
        domain=DOMAIN,
        title=f"Tuxedo Touch ({HOST})",
        unique_id=f"{HOST}:{PORT}:1",
        data=dict(ENTRY_DATA),
    )


@pytest.fixture
def ready():
    """A panel reporting the disarmed-and-ready status."""
    return TuxedoStatus(status="Ready To Arm", color="green")


@pytest.fixture
def config_entry_no_code():
    """An entry with no stored code, so the user is prompted to type one."""
    return MockConfigEntry(
        domain=DOMAIN,
        title=f"Tuxedo Touch ({HOST})",
        unique_id=f"{HOST}:{PORT}:1",
        data={k: v for k, v in ENTRY_DATA.items() if k != CONF_CODE},
    )


@pytest.fixture
def config_entry_with_mac():
    """An entry whose identity is the panel's MAC, as a discovered one has."""
    return MockConfigEntry(
        domain=DOMAIN,
        title=f"Tuxedo Touch ({HOST})",
        unique_id=f"{MAC}_1",
        data={**ENTRY_DATA, CONF_MAC: MAC},
    )
