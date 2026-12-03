# Development

The tests run on Linux under Python 3.14, with the versions the GitHub Tests workflow pins:

```
python3.14 -m venv .venv
.venv/bin/pip install "mypy==1.18.2" "ruff==0.15.21" "pytest-homeassistant-custom-component==0.13.357"
.venv/bin/ruff check .
.venv/bin/ruff format --check .
.venv/bin/python tests/test_api.py
.venv/bin/python -m pytest tests -q --cov=custom_components/tuxedo_touch --cov-fail-under=95
.venv/bin/python -m mypy custom_components/tuxedo_touch
.venv/bin/python tools/validate_local.py
```

`tests/test_api.py` covers the client's pure logic and needs no Home Assistant. `tests/ha` needs `pytest-homeassistant-custom-component`, which brings Home Assistant 2026.8.3 with it, and skips where it is absent. Several tests stand a fake panel up on 127.0.0.1 and talk to it over a real socket through the harness's `socket_enabled` fixture. `tools/validate_local.py` is the offline stand-in for hassfest and the HACS action. mypy is strict and needs Home Assistant installed to mean anything.

Changes are recorded in [CHANGELOG.md](../CHANGELOG.md).

## Quality scale

Built to Home Assistant's Integration Quality Scale, tracked rule by rule in [`quality_scale.yaml`](../custom_components/tuxedo_touch/quality_scale.yaml) with a reason on every exemption. `tools/validate_local.py` checks the file against the pinned rule list, so a rule that is simply missing fails rather than reading as complete. The scale is a core-integration concept; a custom integration builds to the rules and is not scored.
