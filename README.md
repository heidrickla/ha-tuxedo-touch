# Honeywell Tuxedo Touch for Home Assistant

[![HACS](https://img.shields.io/badge/HACS-Default-41BDF5.svg)](https://github.com/hacs/integration) [![GitHub Release](https://img.shields.io/github/release/heidrickla/ha-tuxedo-touch.svg)](https://github.com/heidrickla/ha-tuxedo-touch/releases) [![License](https://img.shields.io/github/license/heidrickla/ha-tuxedo-touch.svg)](LICENSE) [![Validate](https://github.com/heidrickla/ha-tuxedo-touch/actions/workflows/validate.yml/badge.svg)](https://github.com/heidrickla/ha-tuxedo-touch/actions/workflows/validate.yml) [![Tests](https://github.com/heidrickla/ha-tuxedo-touch/actions/workflows/tests.yml/badge.svg)](https://github.com/heidrickla/ha-tuxedo-touch/actions/workflows/tests.yml)

Arm and disarm each partition of a Honeywell Tuxedo Touch WIFI controller, see its keypad display and get problem sensors for the panel and its link, all over your local network with no Total Connect Comfort account.

![The Tuxedo Touch device page with the partition and diagnostic sensors](docs/images/device.png)

The device page, captured against the test suite's fake panel.

## Install

[![Open your Home Assistant instance and open this repository in HACS.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=heidrickla&repository=ha-tuxedo-touch&category=integration)

Press the button, then Download, and restart Home Assistant when it asks.

Manual install: copy `custom_components/tuxedo_touch` into your configuration's `custom_components` folder and restart Home Assistant.

A panel on Home Assistant's own network appears under Settings, Devices & services as a discovered Honeywell Tuxedo Touch; press Add. Otherwise start the setup here:

[![Open your Home Assistant instance and start setting up Honeywell Tuxedo Touch.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=tuxedo_touch)

## Requirements

| Need | Detail |
|---|---|
| Device | Honeywell Tuxedo Touch WIFI, TUXWIFIS or TUXWIFIW, reachable on your LAN |
| Firmware | V5.x, built against `TUXW_V5.3.21.0_VA`; the tuxweb replacement web server is also supported |
| Account | The unit's web login (touchscreen: Settings, Login settings), not the keypad code |
| Keypad code | The 4-digit user code, stored at setup or given with each arm and disarm |
| Network | DHCP discovery and address following need Home Assistant on the panel's network segment |
| Home Assistant | 2026.3 or newer |

## Setup

Setup is one screen. Home Assistant logs in to the panel once to check what you typed before it creates the entry.

| Field | What to enter |
|---|---|
| IP address | The unit's IP address or hostname. A discovered panel does not ask. |
| Web login username | The unit's web login username |
| Web login password | The unit's web login password |
| Port (Advanced) | 443 with HTTPS on, the default; 80 without |
| Use HTTPS (Advanced) | On unless "Secured Web Server Access" is turned off on the unit |
| Keypad user code (Advanced) | Optional. The default code for arm and disarm; empty means you are asked each time |
| Partition number (Advanced) | Default 1. Add the integration once per partition |
| tuxweb token (Advanced) | Only for a panel running tuxweb: the token from `tuxweb --issue-token` |

After setup:

- Reconfigure changes the address, port, scheme, credentials, keypad code or partition.
- Configure, Push stream source, takes the event stream from a relay; empty means the panel.
- Configure, Trust the panel on a computer, downloads the certificate authority Home Assistant issued the panel from.

Home Assistant makes one automatic login attempt per set of credentials, then stops and asks you, because the panel disables every web account after three failed logins. See [Configuration](docs/configuration.md#one-login-attempt-then-it-waits-for-you).

## What you get

| Kind | Name | What it shows or does |
|---|---|---|
| Alarm control panel | Partition N | Arm Home, Arm Away, Arm Night and Disarm; attributes `tuxedo_status`, `tuxedo_color`, `tuxedo_source`, `arming_seconds_remaining` |
| Sensor (diagnostic) | Keypad display | The panel's two-line keypad LCD, faulted zones by name |
| Binary sensor (diagnostic) | Panel offline | On while the VISTA panel reports itself not online |
| Binary sensor (diagnostic) | ECP link | On while the Tuxedo has lost its link to the VISTA panel; tuxweb only |
| Button (configuration) | Renew certificate | Issues and installs a new panel certificate; tuxweb over HTTPS with `certificate_install`. Admin only: a signed-in user who is not an administrator is refused |
| Repairs | Six notifications | HTTPS needed, duplicate entries, certificate trust and renewal, refused credentials |

The panel pushes its state over its own event stream, so a change at the keypad shows in seconds; a 30-second poll backs it. Commands are the standard `alarm_control_panel` actions with an optional digits-only `code`.

## Example

Arm away when everyone has left:

```yaml
automation:
  - alias: Arm the house when it empties
    triggers:
      - trigger: state
        entity_id: zone.home
        to: "0"
        for: "00:10:00"
    actions:
      - action: alarm_control_panel.alarm_arm_away
        target:
          entity_id: alarm_control_panel.honeywell_tuxedo_touch_partition_1
```

Ten minutes after the last person leaves, the partition goes to `arming`, then `armed_away`.

## Documentation

| Page | Covers |
|---|---|
| [Configuration](docs/configuration.md) | Every setup field, reconfiguring, the push relay options, discovery and moving addresses, removal, the login rule |
| [Reference](docs/reference.md) | States, attributes, the diagnostic sensors, repairs, more examples, known limitations |
| [Firmware, tuxweb and HTTPS](docs/firmware.md) | Supported devices, stock and tuxweb differences, certificate verification and renewal |
| [How it works](docs/how-it-works.md) | Push stream and poll, arming confirmation, connection handling |
| [Troubleshooting](docs/troubleshooting.md) | Symptoms and fixes, debug logging, diagnostics |
| [Panel API notes](docs/tuxedo_touch_api_notes.md) | The panel's login, encryption and endpoints |
| [Push stream evidence](docs/push-stream-evidence.md) | Captures behind the push stream design |
| [Development](docs/development.md) | Tests, lint, type checks, quality scale |
| [Changes](CHANGELOG.md) | Release notes |
| [Issues](https://github.com/heidrickla/ha-tuxedo-touch/issues) | Bug reports and requests |
| [License](LICENSE) | License terms |
