# Honeywell Tuxedo Touch for Home Assistant

[![HACS](https://img.shields.io/badge/HACS-Default-41BDF5.svg)](https://github.com/hacs/integration) [![GitHub Release](https://img.shields.io/github/release/heidrickla/ha-tuxedo-touch.svg)](https://github.com/heidrickla/ha-tuxedo-touch/releases) [![License](https://img.shields.io/github/license/heidrickla/ha-tuxedo-touch.svg)](LICENSE) [![Validate](https://github.com/heidrickla/ha-tuxedo-touch/actions/workflows/validate.yml/badge.svg)](https://github.com/heidrickla/ha-tuxedo-touch/actions/workflows/validate.yml) [![Tests](https://github.com/heidrickla/ha-tuxedo-touch/actions/workflows/tests.yml/badge.svg)](https://github.com/heidrickla/ha-tuxedo-touch/actions/workflows/tests.yml)

Local (no cloud) Home Assistant integration for the Honeywell Tuxedo Touch WIFI security controller (TUXWIFIS/TUXWIFIW): arm and disarm each partition, see the panel's keypad display, and get problem sensors for the panel and its link, all over your local network and with no Total Connect Comfort account.

| | |
|---|---|
| Entities | one `alarm_control_panel` per partition (Arm Home, Arm Away, Arm Night, Disarm), a keypad display sensor, a panel offline problem sensor, and on tuxweb an ECP link problem sensor and a Renew certificate button |
| Updates | the panel pushes its state over its own event stream, so a change at the keypad shows in seconds; a 30 second poll backs it. See [How it updates](#how-it-updates) |
| Protocol | the panel's reverse-engineered login and encryption flow, in [docs/tuxedo_touch_api_notes.md](docs/tuxedo_touch_api_notes.md); ported from the [Hubitat driver](https://github.com/heidrickla/Hubitat) of the same name |

## Screenshots

![The Connect to Tuxedo Touch setup screen with the Advanced section collapsed](docs/images/setup.png)

Setup asks for the panel's address and web login; port, HTTPS, keypad code, partition and tuxweb token wait in Advanced.

![The Tuxedo Touch device page with the partition and diagnostic sensors](docs/images/device.png)

The device page, captured against the test suite's fake panel.

## Requirements

- Home Assistant 2026.3 or newer. The integration's icon and logo ship in the repository and are served by Home Assistant from that release on. That is the only floor - the DHCP discovery described below needs nothing newer.
- A Tuxedo Touch WIFI unit reachable on your LAN. Its **DHCP lease** is how Home Assistant discovers the panel and learns which unit it is talking to, so leaving the panel on DHCP - with a reservation if you want its address fixed - suits this integration better than a static address set on the unit itself. Where Home Assistant sees the lease it knows the panel's MAC and follows a changed address by itself, though polling stops for the gap between the lease changing and Home Assistant seeing the new one. An install routed or VLAN-separated from the panel sees no lease, is identified by address, and has to be corrected under Settings -> Devices & Services -> Configure. See "How the panel is identified" below.
- Its **web login username and password** (Settings on the touchscreen -> Login settings). This is different from the 4-digit keypad user code used to arm/disarm.
- The 4-digit keypad user code, stored at setup under Advanced (used as the default arm/disarm code) or entered each time from the Home Assistant UI/automations.

## Installation

[![Open your Home Assistant instance and open this repository in HACS.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=heidrickla&repository=ha-tuxedo-touch&category=integration)

1. Press the button above, then Download in HACS, and restart Home Assistant when it asks.
2. A panel on Home Assistant's own network appears under Settings, Devices & services as a discovered Honeywell Tuxedo Touch; press Add. Otherwise press this button to start the setup:

[![Open your Home Assistant instance and start setting up Honeywell Tuxedo Touch.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=tuxedo_touch)

The setup is one screen:

1. Connect to Tuxedo Touch: enter the panel's IP address and its web login username and password, and press Submit. A discovered panel does not ask for the address.
2. Home Assistant logs in to the panel once to check them, and the entry is created.

The Advanced section of that screen holds the port and HTTPS, a keypad code to store for automations, the partition and the tuxweb token; the defaults fit a stock single-partition panel. A failed check opens it, with what was typed kept.

Without the buttons: in HACS search for Honeywell Tuxedo Touch, download it and restart; then Settings, Devices & services, Add integration, Honeywell Tuxedo Touch. Manual install: copy `custom_components/tuxedo_touch` into your configuration's `custom_components` folder and restart.

If no discovered card appears (Home Assistant is routed away from the panel, or the panel holds a static address and issues no lease), add the panel by hand as above; see [Discovery](#discovery-and-moving-addresses).

### Installation parameters

| Field | Where | Meaning |
|---|---|---|
| IP address | First screen | IP address or hostname of the Tuxedo Touch unit on your LAN. A discovered panel does not ask for this - the lease supplies it. |
| Web login username | First screen | The unit's web login username (touchscreen: Settings -> Login settings), not the keypad code. |
| Web login password | First screen | The unit's web login password. Masked; never shown again once stored. |
| Port | Advanced | The web server port on the unit. 443 with HTTPS enabled (the default state), 80 without. |
| Use HTTPS | Advanced | On by default. Required whenever "Secured Web Server Access" is enabled on the unit, which it is unless you turned it off. |
| Keypad user code | Advanced | Optional. The 4-digit user code used as the default for arm and disarm so automations and dashboards need not supply one. Masked; never shown again once stored. Leave it empty to be asked for a code on every arm and disarm. |
| Partition number | Advanced | The panel partition this entry controls. Default 1. Add the integration once per partition for a multi-partition panel. |
| tuxweb token | Advanced | Optional, and empty on stock firmware. Only for a panel running the tuxweb replacement web server: the token issued on the panel with `tuxweb --issue-token`. Masked; never shown again once stored. See [tuxweb, the replacement web server](#tuxweb-the-replacement-web-server). |

Setup performs a real login against the panel before the entry is created, so a wrong password, an unreachable address or a panel that answered oddly is caught on the form with a message that says which. This is true of the discovered panel's form too: the address comes from the lease, everything else is asked for and checked the same way. On a panel running tuxweb the check is one token-gated status read instead of a login, and a wrong or missing token is named as such on the form.

**On HTTPS** (under Advanced): leave it enabled unless you have specifically disabled "Secured Web Server Access" in the unit's settings. The unit's command endpoints redirect to HTTPS regardless of the scheme you request whenever that setting is on, so mixing an HTTP login with HTTPS-only commands would silently break arming and disarming. The integration detects the redirect and raises a repair notification that switches the entry over for you. See [docs/tuxedo_touch_api_notes.md](docs/tuxedo_touch_api_notes.md) for the full writeup.

### Reconfiguring

Settings -> Devices & Services -> Honeywell Tuxedo Touch -> Reconfigure changes the address, port, scheme, credentials, keypad code or partition. The password and keypad code fields come up empty; leaving them empty keeps the stored values. The entry keeps the panel identity it already has - a reconfigure moves an entry, it never turns it into a different panel - and its title follows the new address unless you renamed the entry. The only settings outside this form are the two push-source options below, and they are empty in the supported configuration.

The panel answers one client at a time, so the form takes care not to compete with the polling it is reconfiguring. Changing only the keypad code or the partition contacts the panel not at all: nothing the login depends on has changed, and the entry is already proof that what it does depend on works. Changing the address, port, scheme, username or password does need a login, so the entry is stood down for the moment that check takes and set up again straight afterwards - on the new settings if they worked, on the old ones if they did not. That applies to an entry that is retrying as much as to one that is polling: the state you most often reconfigure from is a panel that has moved, and a retry on the clock logs into the panel just as a poll does. Without this, the check competes with the entry for the panel's only connection, and contention on this unit is a hang rather than a refusal: the form waits out its timeout and reports "Failed to connect" about a panel that is perfectly well.

Standing the entry down stops it starting new work, and the check then takes over the connection it was using rather than opening a second one: every request this integration makes goes out on the same key in Home Assistant's connection pool, so a socket left idle by the poller is the socket the check picks up. That matters because the unit counts connections, not sessions - a second one is accepted and then answered with silence.

When the panel starts refusing the stored credentials, Home Assistant stops polling and asks for them again rather than re-running the login handshake against doomed credentials every thirty seconds.

### Configuration parameters

Settings, then Devices & services, then Configure on the Tuxedo Touch entry. Both fields are empty by default and that is the supported configuration: the panel serves its own push stream and neither parameter applies. Saving the form reloads the entry, so a change takes effect immediately rather than at the next restart.

| Parameter | Accepts | Default |
|---|---|---|
| `push_url` | Full https URL of a relay that serves the push stream, including the path, for example `https://relay.example:8081/SimpleDebugger.interface/G.`. No user name or password in it | empty, meaning the panel |
| `push_token` | A credential the relay expects, required with `push_url`. Sent both as an `Authorization: Bearer` header and as a `tuxweb_token` cookie, because a relay may gate on either. The form never shows the stored token; blank keeps it | empty |

Clear `push_url` to take the stream from the panel again; that clears the token too. A blank is stored as absent, not as an empty string.

**Only the stream moves.** Login and every command still go to the panel, and that is a constraint rather than a simplification. The panel answers `302` to https on the REST namespace when it is addressed over plain HTTP, whatever credentials are presented, so commands cannot be redirected; and it binds a session to the address that created it, so a consumer that logged in against the panel has to keep talking to the panel for everything else. A half-redirected setup presents as a random logout.

**A relay receives the push token and nothing of the panel's**: no session cookie, no tuxweb token, and opening the relay stream spends no panel login. Nothing else moves: the relay cannot arm or disarm anything, because commands never leave the panel, and a relay-fed entity goes unavailable when the panel's own poll stops answering rather than coasting on forwarded state.

**A relay's URL must be https, with a certificate this Home Assistant trusts.** An entry holding a relay URL that is not https keeps the stream closed and runs on the status poll until the URL is changed.

Why a relay is worth having at all: firmware that gates the push path on a session needs one, and a relay can hold a single upstream subscription and fan it out. That matters to the panel rather than to throughput, because every registration makes it flush its reply queue, so one subscriber costs it less than three.

### Discovery and moving addresses

The panel announces nothing on mDNS or SSDP, but it is a DHCP client and its lease is distinctive: the unit's network interface uses Resideo's `00:D0:2D` OUI and it puts `Tux` followed by the twelve hex digits of its own MAC in the lease hostname - for example `Tux00D02D000001`. The manifest matches on both together, so another vendor's device is never offered as a Tuxedo panel.

**A panel you have not added** shows up under Settings -> Devices & Services as a discovered device. Opening it asks only for what a lease cannot say: the web login username and password, with the keypad code, the partition, the port and the HTTPS toggle under Advanced in case you store a code, use another partition or turned "Secured Web Server Access" off. The integration logs in to the panel before creating the entry, exactly as the manual form does, and keys the entry on the MAC the lease carried.

**A second partition is added by hand.** Discovery offers a panel once. As soon as one entry carries the panel's MAC, later leases from it are treated as a move rather than a new device, so the discovered card does not come back for partition 2. Add it with Settings -> Devices & Services -> Add integration -> Honeywell Tuxedo Touch, giving the same address and, under Advanced, the other partition number; the next lease Home Assistant sees for that address hands the new entry the panel's MAC, and from then on both entries move together.

**A panel you ignore stays ignored.** Dismissing the discovered card with Ignore keeps Home Assistant from raising it again, however often the panel renews its lease. Undo it with Settings -> Devices & Services -> the three-dot menu -> Show ignored integrations.

**A panel that moves** is followed automatically. Home Assistant hands over the new lease, the stored address is corrected on every entry for that panel - one per partition - and the integration reloads. The entry's title follows the new address unless you renamed the entry. An entry you added by hand was keyed on its address; the first lease Home Assistant sees for that address gives it the panel's MAC instead, and from then on it moves with the panel too.

All of this needs Home Assistant to see the lease, which means it is on the panel's own network segment. A routed or VLAN-separated install is identified by address and has to be corrected by hand - see "How the panel is identified" under Known limitations.

### Removing it

Settings -> Devices & Services -> Honeywell Tuxedo Touch -> the entry's menu -> Delete. That removes the entry, its device, its entity and any repair notification it raised. Nothing is written to the panel at any point, so there is nothing to undo on the unit; the web login account you used stays as it was.

## Examples

Arm away when everyone has left, disarm when the first person is home:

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
  - alias: Disarm when someone comes home
    triggers:
      - trigger: numeric_state
        entity_id: zone.home
        above: 0
    conditions:
      - condition: state
        entity_id: alarm_control_panel.honeywell_tuxedo_touch_partition_1
        state: armed_away
    actions:
      - action: alarm_control_panel.alarm_disarm
        target:
          entity_id: alarm_control_panel.honeywell_tuxedo_touch_partition_1
```

Notify when the alarm goes off, with the panel's own words:

```yaml
automation:
  - alias: Alarm triggered
    triggers:
      - trigger: state
        entity_id: alarm_control_panel.honeywell_tuxedo_touch_partition_1
        to: triggered
    actions:
      - action: notify.mobile_app_phone
        data:
          message: >
            The alarm is sounding. Panel says:
            {{ state_attr('alarm_control_panel.honeywell_tuxedo_touch_partition_1', 'tuxedo_status') }}
```

Arm home from a dashboard without storing the code, passing it in the call instead:

```yaml
script:
  arm_stay_with_code:
    fields:
      code:
        selector:
          text:
            type: password
    sequence:
      - action: alarm_control_panel.alarm_arm_home
        target:
          entity_id: alarm_control_panel.honeywell_tuxedo_touch_partition_1
        data:
          code: "{{ code }}"
```

Announce the exit delay as the panel counts it down, and again when it has armed:

```yaml
automation:
  - alias: Call the exit delay out loud
    triggers:
      - trigger: state
        entity_id: alarm_control_panel.honeywell_tuxedo_touch_partition_1
        attribute: arming_seconds_remaining
    conditions:
      - condition: template
        value_template: >
          {{ trigger.to_state.attributes.arming_seconds_remaining in [30, 10] }}
    actions:
      - action: tts.speak
        target:
          entity_id: tts.piper
        data:
          media_player_entity_id: media_player.hallway
          message: >
            {{ trigger.to_state.attributes.arming_seconds_remaining }} seconds
            to leave.
```

## Supported devices

| Device | Notes |
|---|---|
| Honeywell Tuxedo Touch WIFI (TUXWIFIS, TUXWIFIW) | Verified against firmware `TUXW_V5.3.21.0_VA`. Other V5.x releases are expected to behave the same. |
| Tuxedo Touch on ~V4.x firmware | Not covered: the integration is built against V5.x. It always logs in first. |

The panel behind the Tuxedo (a VISTA-series control) is not addressed directly; the Tuxedo's own web API is the only thing spoken to.

## Firmware differences

Everything this integration does works on **stock Honeywell firmware**, and that is the only assumption it makes. Nothing here requires a modified panel.

The panel has no version, model or firmware endpoint of any kind — confirmed from the vendor's own `script/tuxapi.js`, where the whole API surface is enumerated. The firmware string is readable only on the unit's own screen. **So this integration cannot tell a stock panel from a patched vendor build, and therefore assumes the strictest case in every instance where behaviour differs.**

| Behaviour | Stock firmware | Modified firmware |
|---|---|---|
| Failed web logins | Three disable **every** web account, permanently, with no timeout. Recovery needs someone at the touchscreen: account setup, Enable All, Apply. | Some builds allow five and clear themselves after five minutes. |
| What this integration does | Spends **one** automatic login attempt per credential set and then waits for you — see [One login attempt, then it waits for you](#one-login-attempt-then-it-waits-for-you). | Identical. The safe behaviour is the same behaviour, so no detection is needed. |

That table has one row because one row is all that differs between stock and a patched vendor build. It exists so the pattern is established: **if a capability needs a firmware this integration cannot detect, it is documented here as unavailable on stock rather than assumed present.** Any such capability has to be optional, detected before use, and absent without complaint — probing an unknown endpoint to find out what a panel does with it is not something this integration will do on someone else's alarm.

### tuxweb, the replacement web server

The one question the integration does ask is `GET /system_http_api/API_REV01/GetCapabilities`, once, when an entry is set up. Stock firmware answers it with its ordinary 404 for an unknown endpoint (measured, and permanent), and nothing else changes: the endpoint needs no session, no login is spent on the question, and the entry runs on the stock contract. A panel running **tuxweb** — the replacement panel web server developed alongside this integration — answers 200 with a JSON body whose `capabilities` list is the only thing branched on; the `firmware` and `contract` fields in it are for people, and a capability string this integration does not know is ignored. A panel that cannot be reached at all fails the question the way it would fail a poll: a setup retry, with nothing remembered from a connection that never happened.

On tuxweb the same paths carry a simpler contract, and the client keeps a second path for it beside the stock one rather than papering over the difference:

| | Stock firmware | tuxweb |
|---|---|---|
| Authentication | Challenge/HMAC login, a per-session AES key, `authtoken` and `identity` headers, a session cookie | A pre-shared bearer token, issued on the panel with `tuxweb --issue-token <label>` (64 hex characters) and sent as `Authorization: Bearer`. No login page, no key page, no AES. |
| Event stream | Same path and frames, on the session cookie | Same path, byte-identical frames, on the bearer token |
| Arm and disarm reply | 200 means the command was *sent*; what the panel did arrives on the stream | 200 means the panel *acted* (its state flipped); 504 means sent and not confirmed within eight seconds, which fails the call rather than leaving a state assumed |
| Status read | The ECP-fed cache, which can answer `Not available` | The live state model the stream is fed from, carrying the armed flag |
| A refused credential | Counts towards the three-strike lockout above; the integration stops and asks you | A 401. Nothing is counted and nothing locks, so the integration asks you for the current token and records no lockout |

Issuing or revoking a token takes effect at once on tuxweb from firmware v17, and at tuxweb's next start on earlier builds.

The token goes in the **tuxweb token** field, optional on every form and blank on every stock panel. Which of the two contracts a panel speaks comes from asking it, not from whether a token was typed: a token given to a stock panel is stored and not used, and a tuxweb panel given none is asked for one on the re-authentication card rather than failing to connect. The diagnostics download says which contract an entry is on (`firmware`) and what the panel declared (`capabilities`); the token itself is redacted like the password.

**Stock is the default, and the answer is re-checked when it stops fitting.** The question is asked once at setup and the answer kept, with one exception: a refusal that is consistent with tuxweb no longer being there - a 401 on the token, the stream redirected to a login page, or a tuxweb path answering 404 - is asked about once more before it is believed, with the same GET and under the same rules (no session, no login, and a connection failure raised rather than read as an answer). A panel still declaring its capability list makes the refusal real, and it is reported exactly as above. A panel declaring none has gone back to stock under a running entry, and the entry talks to it as stock from its next request, with one warning in the log and no re-authentication card - the panel said nothing about the web credentials the entry also holds. One re-check per refusal and never a retry of the refused request, so a panel refusing a genuinely bad token cannot put the integration in a loop of questions; a stock entry is never re-asked, because a stock 401 is a session to renew; and a panel moving *to* tuxweb still takes a reload of the entry.

### HTTPS

With Use HTTPS on, how the connection is made follows the firmware.

- **Stock firmware**: the integration connects the way the panel's built-in certificate and TLS stack require, as it always has.
- **tuxweb**: the first time the integration reaches the panel, it takes the certificate authority the panel presents and keeps it only after a second request verifies the panel's certificate against it, host name included. From then on every connection to that panel - status, commands and the event stream - is verified against that authority, and nothing falls back to an unverified connection. A new entry stores the authority when it is created, with nothing to enter.
- **After a firmware update**: an entry set up while the panel ran stock firmware stores no authority on its own. When it finds the panel running tuxweb - on its next start, or when the panel answers again after the update's restart - it checks the authority the panel presents the same way and raises the **Tuxedo Touch (...) runs the updated firmware, and its certificate can be trusted** repair, and goes on connecting as before until it is accepted. Opening it shows the authority's subject, issuer and SHA-256 fingerprint and when the panel's certificate expires; submitting stores the authority and reloads the entry, which from then on verifies every connection. A reconfigure or reauthentication does not store the authority either; only this repair does. An entry with no tuxweb token is asked for one on the same form. A panel whose certificate does not verify against the authority it presents raises no repair.
- **A changed certificate**: if the panel later presents a certificate that authority did not issue, its status, commands and event stream stop, no login is sent, and the entry raises the **Tuxedo Touch presents a certificate this entry does not trust** repair. Opening it shows the certificate authority the panel presents now - subject, issuer, SHA-256 fingerprint - and when the panel's certificate expires; submitting stores the new authority and reloads the entry. If the panel has gone back to stock firmware, the repair offers to remove the stored authority instead.

The diagnostics download reports `tls` as `verified`, `legacy` (stock firmware, or a tuxweb panel whose certificate could not be verified against the authority it presents) or `plain` (HTTP), and with a stored authority its subject and SHA-256 fingerprint. `trust_pending` is true while the firmware-update repair is waiting to be accepted.

### The panel's certificate, issued by Home Assistant

A panel running tuxweb over HTTPS that declares the `certificate_install` capability can be given its certificate by Home Assistant, with no commands to run. On stock firmware, over plain HTTP, or on a tuxweb panel that does not declare the capability, none of this appears and nothing changes.

- **The button**: the panel's device gets a **Renew certificate** button, under its configuration entities. Pressing it has Home Assistant issue the panel a new certificate and install it: the first time, Home Assistant creates a certificate authority for this entry and keeps it, and every later certificate comes from the same authority. The certificate names the panel's address and lasts 397 days; its private key goes to the panel once and is not kept. The entry then trusts the new authority and reloads, and every connection is verified against it. The button works only once the entry verifies the panel (see above), because the new key is sent on that connection. The authority is stored before the certificate is sent, and every connection already trusts it beside the one pinned, so the panel's next certificate verifies even if its answer is lost on the way, and the next press uses the same authority. If the panel refuses the certificate, the error names the reason - for example `tls_not_configured`, `key_mismatch` or `write_failed` - and the panel keeps its certificate and the entry its pin.
- **Who can press it**: The button refuses a signed-in user who is not an administrator; an automation or script can press it. All it does is replace the panel's own certificate with a new one from the same authority.
- **Automatic renewal**: Home Assistant renews the certificate by itself when the panel's address changes (DHCP discovery or a reconfigure) and the panel still presents the certificate it issued for the old address, and when the certificate the panel presents expires within 30 days. A certificate Home Assistant issued that has already expired is renewed the same way, when the entry starts or by the daily check; as for a move, the new certificate and key go only over a connection to that exact certificate, so the panel has to prove it holds that certificate's key and only its name and dates are not compared. The expiry is checked when the entry starts and then once a day, never on every poll. A renewal that fails logs one warning and raises the **Tuxedo Touch could not renew the panel's certificate** repair, which says why; after the panel refuses a certificate, Home Assistant does not send it one again by itself, across restarts too: an entry that cannot start keeps retrying, but only reads the panel's certificate. Submitting the repair tries again whether or not the entry is loaded, and so does pressing Renew certificate while it is. The refusal also ends when the daily check finds no renewal due. The repair goes away when a renewal succeeds, when the panel no longer declares `certificate_install`, when the daily check finds the certificate needs no renewal, and with the entry.
- **Trusting it on a computer**: once Home Assistant has created the entry's authority, the entry's options (the Configure button) offer **Trust the panel on a computer**. It shows the authority's subject and SHA-256 fingerprint and a link to download it, valid for five minutes and only for an administrator. On Windows, open the downloaded file, choose Install Certificate and place it in Trusted Root Certification Authorities. On macOS, open it in Keychain Access and set it to Always Trust. Firefox keeps its own list: import the file in its certificate settings, under Authorities. Closing the form changes nothing.

The diagnostics download reports `certificate_install` (whether the panel declared it), `ca_issued_by_home_assistant`, the authority's subject and fingerprint under `home_assistant_ca`, and `cert_not_after`. The authority's private key is never in it.

## Supported functions

One `alarm_control_panel` entity per configured partition, named **Partition N** under the device **Honeywell Tuxedo Touch**. A new entity gets the entity id `alarm_control_panel.honeywell_tuxedo_touch_partition_1`; an entity already in the registry keeps the entity id it has.

| Panel status (`tuxedo_status` attribute) | Entity state |
|---|---|
| Ready To Arm, Ready Fault, Not Ready, Not Ready Fault | `disarmed` |
| Armed Stay, Armed Stay Fault | `armed_home` |
| Armed Away, Armed Away Fault | `armed_away` |
| Armed Night, Armed Night Fault, Armed Instant, Armed Instant Fault | `armed_night` |
| `NN  Secs Remaining` (exit delay) | `arming` |
| Entry Delay Active | `pending` |
| Not Ready Alarm, Armed Stay Alarm, Armed Away Alarm, Armed Night Alarm, Armed Instant Alarm | `triggered` |
| `Not available` | `unavailable` - the panel's status cache was empty, and only the 30 s poll can ever see this; see [How it updates](#how-it-updates) |
| Anything else | `unknown` |

The table applies to whichever of the two sources in [How it updates](#how-it-updates) reported the state. `Ready To Arm` and the exit-delay countdown are the texts that have been observed arriving on the push stream; the armed spellings are the ones the 30 s poll returns, and the stream is assumed to spell them the same way. If it turns out not to, the stream still says whether the partition is armed, and the poll is let through to name the mode - the state stays right, at the poll's granularity.

Commands are the alarm panel domain's own actions: `alarm_control_panel.alarm_arm_home` (Stay), `alarm_arm_away`, `alarm_arm_night` and `alarm_disarm`. Each takes an optional `code` of digits only; without one the keypad code stored at setup is used. A code holding anything but digits is refused before a request is built. There are no actions, triggers or conditions of this integration's own.

The entity carries four attributes:

| Attribute | What it is |
|---|---|
| `tuxedo_status` | the panel's own status string, as reported |
| `tuxedo_color` | the colour the panel showed it in: `green`, `red` or `yellow`, **lower case whichever source reported it** (the poll's own word is `Green`, and is lower-cased on the way in) |
| `tuxedo_source` | where it came from: `stream` (the panel pushed it), `poll` (the 30 s status read) or `assumed` (a command the panel accepted but neither source reported) |
| `arming_seconds_remaining` | seconds left of the exit delay while the state is `arming`, `null` otherwise |

### The keypad display

`sensor.honeywell_tuxedo_touch_keypad_display`, a diagnostic entity under the same device, shows the panel's own two-line keypad LCD as the event stream carries it. It is the one place the panel says which zone is faulted **by name**, and the `Check`, bypass, trouble and AC-loss text nothing else exposes. The state is the two lines joined with a single space, whitespace collapsed - `****DISARMED**** Ready to Arm`, say - and the attributes are `line_1` and `line_2` as the panel drew them and `raw`, the record as it arrived. A state longer than Home Assistant's 255-character limit is cut, with the full text still in the attributes.

Two things to know, both measured on a live arm and disarm:

- **During an exit delay the LCD repaints every ~2 s** (`May Exit Now  60`, then 58, 56 ...), so the sensor changes state at that rate for the length of the delay. That is normal and bounded. If the recorder churn bothers you the answer is a recorder `exclude` for this entity, not a slower sensor: a dropped repaint is a wrong display.
- **The LCD's countdown and the alarm entity's are different numbers, by design.** The LCD shows a 60-second "exit now" window while the status frame counts the whole exit delay, so the two disagree throughout arming. `arming_seconds_remaining` is the countdown; this sensor is the panel's words. Do not derive one from the other.

The sensor is `unavailable` whenever the stream is down - the text has no other source, so a line from before a drop is a line nothing is vouching for - and `unknown` from the moment the stream is back until the panel next draws. On stock firmware the panel sends its display only while someone has its own `/console.html` page open, so there the sensor mostly reads `unknown`; tuxweb holds that mode on.

### The ECP link

`binary_sensor.honeywell_tuxedo_touch_ecp_link`, a diagnostic `problem` sensor under the same device, is `on` for as long as the Tuxedo says it has lost its ECP link to the VISTA panel behind it - the condition that takes the alarm entity `unavailable` (see [Troubleshooting](#troubleshooting)). An unavailable alarm entity is not something an automation can notify on; this is. It is `unavailable` while the stream is down, because the stream is the only thing that can see the link, and on a relay-fed entry also while the panel's own poll is failing.

**It exists only on tuxweb**, which declares the `panel_link_state` capability. The same marker does arrive on stock firmware, as a side effect of the vendor's producer, and the integration acts on it there too - but nothing on stock promises it, and a problem sensor reading `off` because the promise was never made would look exactly like one reading `off` because the link is fine. The diagnostics download reports `ecp_link_down` on every firmware.

The link-down marker is the `-1` status code the Tuxedo's own status producer writes when it cannot hear the panel. On tuxweb the sensor needs firmware v16 or later, which prints that code signed.

### The panel's own online state

`binary_sensor.honeywell_tuxedo_touch_panel_offline`, a second diagnostic `problem` sensor, is `on` while the VISTA reports **itself** as not online - the panel answering the Tuxedo's status poll with its busy, downloading or offline state - and `off` once it reports online again. This is a different fact from the ECP link: that sensor says whether the Tuxedo can *hear* the panel, this one what the panel *says about itself*, and the firmware sets the two independently, so a panel can be talking and offline, or silent and, as far as anyone last knew, online. An automation that wants "the alarm is not fully in service" watches both. While it is `on`, the `panel_online_status` attribute carries the panel's own code (`2`..`4`, or `-1` when the link is down at the same time), and the alarm entity keeps following the status text, which is the panel's real prompt.

It exists on **both** firmwares: the record it reads is the vendor's own producer, put on the wire by stock and by tuxweb alike, so there is no promise to gate on. Like the link sensor it is `unavailable` while the stream is down. On tuxweb it needs firmware v16 or later, which relays the record.

## Use cases

- Arm away when the last person leaves and disarm when the first arrives, with the keypad code stored so automations need not carry it.
- Arm home at bedtime from a dashboard tile or a voice assistant, and be told if the panel refused because a zone was faulted.
- Notify a phone when the panel goes into alarm, from a Tuxedo that has no keypad bus interface (Envisalink or similar) attached.
- Keep the Tuxedo's lighting, thermostat and lock features out of Home Assistant while still owning the alarm from it - only security is implemented here.
- Count the exit delay down on a dashboard, or hold a "leaving the house" scene until `arming_seconds_remaining` reaches zero - the panel pushes it once a second.

## How it updates

**The panel pushes its state, and that is what the entity shows.** As soon as an entry is set up, the integration opens one long-lived request to the panel's event stream and holds it open for the life of the entry. The panel reports partition status on it as it happens - an arm, a disarm, and the exit-delay countdown a second at a time - so a change made at the keypad reaches Home Assistant in seconds rather than at the next poll. The `tuxedo_source` attribute says `stream` when the state came from there.

The 30-second status read does two smaller jobs: it is the first read at setup, which is what proves the address, the scheme and the credentials, and it is the fallback whenever the stream is not connected. While the stream is delivering, what the poll reads is ignored rather than written over the pushed status - with one exception, described below.

The panel's `GetSecurityStatus` endpoint reads a cache its firmware can fill only from a message on the alarm bus, and answers the literal `Not available` while that cache is empty; on a quiet house that can last hours. The event stream does not read that cache, so on firmware that has the stream the condition does not reach the entity. On firmware without the stream, a poll answering `Not available` is a failed read, not a state, on the first poll after a load as much as on the hundredth.

The entity is available while **either** source is working, and unavailable only when both are down - so a poll answering `Not available` while the stream is up is not an outage of anything. The stream counts once it has something to show rather than the moment its socket opens: an entry that loads during a `Not available` spell stays `unavailable` for the second or two before the first pushed status, instead of going `unknown` with nothing behind it. When the stream drops it reconnects on its own, with a wait that doubles up to five minutes and resets the moment a connection comes up; the first status poll that reaches the panel after polls had failed ends the wait, so a panel back from an outage has its stream back within one poll; the log gets one line when it goes and one when it returns. A panel whose firmware has no such endpoint answers 404, the stream stops asking, and the integration runs on the poll alone.

### Arming and disarming

Arm and disarm answer HTTP 200 with an empty body: the panel says what it did on the event stream, seconds later, and not in the reply. So a command waits for the panel's own report, for up to eight seconds. If none arrives, the integration polls; if the poll cannot show the change either, the entity shows the state that was asked for and marks it `assumed` in `tuxedo_source`, because nothing confirmed it. The next real status from either source replaces it. A poll that was already in flight when the command went out is discarded rather than allowed to flip the entity back.

On a panel running tuxweb the reply itself is evidence: 200 is sent only once the panel has been seen to act, and a command it did not act on within eight seconds comes back as 504 and fails the call with that reason — nothing is assumed. The stream and the poll still come first, because they name the mode and the reply does not; when neither can speak, the state that was asked for is shown with `tuxedo_source` set to `command` rather than `assumed`, because the panel confirmed it.

### When the two sources disagree

The stream says outright whether the partition is armed, but never in which mode - the mode comes from the display text. A display text this integration does not recognise therefore settles nothing, and that is the one case where the poll's own reading is let through to settle it. Everything in the table under [Supported functions](#supported-functions) is recognised on both sources; a firmware spelling a mode some other way would take this path rather than showing `unknown` for ever.

The entry loads through an outage of either kind. A panel that answers `Not available` has answered - address, port, scheme and credentials are all proven by that reply - so refusing to set the entry up would take the device, the entity and its history away for as long as it lasted.

Requests go out on Home Assistant's own HTTP connection pool rather than a pool of this integration's own, and every client here - each entry's poller, and the checks the setup and reconfigure forms run - shares one pool key, so a check takes over the connection the poller left idle rather than opening a second one. Sharing the key is what makes the takeover possible; it does not by itself cap us at one connection, because two requests of ours that overlap in time are two connections. What keeps them from overlapping is the reconfigure form's stand-down: it unloads the entry, which stops the next poll, and waits for any poll already in flight to finish before the check dials the panel. That is the point rather than a detail: the unit serves one connection at a time and answers a second with silence, so anything of ours that opened its own would starve the poller instead of queueing behind it.

The pool keeps an idle connection for fifteen seconds. A thirty-second poll therefore opens a fresh one each time and pays for the panel's slow legacy TLS handshake once per poll, and for the second half of every interval nothing of ours is polling the panel.

The event stream is a second connection and it is held open permanently, which sounds like exactly the contention described above and is not: the panel's stream endpoint is measurably not subject to that limit. Two clients have each held a stream while commands went out on a separate request, all three served at once, and six connect-disconnect cycles on one session reclaimed their slot every time. So the stream can be held while the poll, a setup check and the panel's own web UI all work. Unloading an entry cancels it and waits for the cancellation, so a returned unload still means nothing of ours is on the panel - which is what the reconfigure form relies on before it dials.

## Repairs

Six conditions cannot be cleared by retrying, so they arrive as repair notifications under Settings -> System -> Repairs rather than as log lines.

| Notification | What it does |
|---|---|
| **Tuxedo Touch needs HTTPS** | The panel redirected the API to HTTPS because "Secured Web Server Access" is on. Opening the notification and submitting turns on Use HTTPS for that entry, moves port 80 to 443 (any other port is left as you set it) and reloads the integration. |
| **Two Tuxedo Touch entries reach one panel** | Two entries reach the same panel and partition - by different addresses, or by the same address on ports 80 and 443 - so only one of them can hold the panel's identity. The notification names both entries; remove whichever you do not want and the other adopts the panel's MAC on the panel's next DHCP lease. |
| **Tuxedo Touch presents a certificate this entry does not trust** | A tuxweb panel presented a certificate that the certificate authority stored for the entry did not issue. Opening the notification shows the authority the panel presents now and its fingerprint; submitting trusts it and reloads the integration, or, for a panel back on stock firmware, removes the stored authority. See [HTTPS](#https). |
| **Tuxedo Touch (...) runs the updated firmware, and its certificate can be trusted** | An entry set up on stock firmware found the panel running tuxweb, and the certificate authority the panel presents verifies its certificate. Opening the notification shows the authority and its fingerprint, and asks for a tuxweb token if the entry has none; submitting stores the authority and reloads the integration, after which every connection is verified. See [HTTPS](#https). |
| **Tuxedo Touch could not renew the panel's certificate** | Home Assistant tried to renew the certificate it issued to the panel - because the panel's address changed or its certificate expires within 30 days - and the panel refused it or could not be reached. The notification names the reason. After a refusal nothing is sent again on its own, across restarts too. Put the cause right, then open the notification and submit it, which reloads the entry and asks the panel once more; Renew certificate on the panel's device does the same while the entry is loaded. See [The panel's certificate, issued by Home Assistant](#the-panels-certificate-issued-by-home-assistant). |
| **Tuxedo Touch is refusing the stored credentials** | Credentials that used to work are being refused, most often because the web password was changed at the keypad. It stands beside the re-authentication card and carries what the card has no room for: that Home Assistant has stopped trying deliberately, and that guessing is itself the danger. See [One login attempt, then it waits for you](#one-login-attempt-then-it-waits-for-you). |

They disappear on their own when the condition goes - including when you fix the panel's HTTPS setting from the touchscreen instead, or re-authenticate successfully - and when the entry is deleted.

## One login attempt, then it waits for you

**Home Assistant makes at most one automatic login attempt per set of credentials, and then stops until you give it different ones.** Not one per poll, not one per stream reconnect and not one per restart: one, for the life of those credentials.

The panel counts failed web logins and acts on the count. On unpatched firmware **three failed logins disable every web account it has** - permanently, with no timeout and no self-clear. The only way back is at the unit: Setup, then the account screen, re-enable web access, Enable All, Apply. Patched firmware allows five and clears itself after five minutes, and the panel publishes its version nowhere a client can read, so this integration behaves as though every panel is the unforgiving kind.

A longer retry interval would not do instead. Anything that retries automatically reaches three eventually; only stopping avoids it. So when the panel refuses the stored credentials - a web password changed at the keypad, an account disabled - on a poll, an arm, a disarm or the event stream, the poll stops, the event stream stops rather than backing off, the refusal is written on the config entry at once so a restart or reload spends nothing either, and Home Assistant asks you.

At the keyboard that means:

- **Submitting the credentials that are already stored is answered without asking the panel.** They are the ones it has refused, so sending them again would cost an attempt and learn nothing.
- **Each different username or password you submit costs exactly one attempt.** Type the one you believe is right rather than working through a list.
- **Reconfigure works as a way back too**, on the same terms: it probes once when you change something the login depends on, and a probe the panel accepts clears the entry's refused state. Changing only the partition or the keypad code probes nothing and changes nothing here.
- If you restored the *same* password at the panel, neither form will re-test it - by design, since it is the one the panel refused. Delete the entry and add it again, which logs in once as any new entry does.
- If the panel refuses credentials you are sure of, its web accounts are most likely disabled already. Re-enable web access at the touchscreen. Waiting five minutes and trying once more helps only on patched firmware, where the lockout clears itself.

## Known limitations

- Only security arm/disarm/status is implemented. The panel's API also exposes lighting, thermostat, door lock, scene, and garage door control, which this integration does not implement.
- **The event stream carries the alarm state and nothing else.** Zone-level detail and the event log are not obtainable from this panel over HTTP by any route: there is no zone endpoint, the configuration files are not served, and the one command that would report zones is accepted and answered by nothing. For zones, use an ECP-bus integration (Envisalink, esphome-vistaECP) on the same panel.
- **The status feed can still go quiet on firmware without the stream.** While the poll is the only source and the panel answers `Not available`, it is reporting no status at all, so the entity is `unavailable`: it cannot see changes made at the physical keypad, and because Home Assistant skips unavailable entities in service calls, it cannot be armed or disarmed from Home Assistant either until a real status arrives. The panel's own touchscreen is unaffected throughout - the command path and the status-reporting path fail independently on this firmware. On firmware that has the event stream this cannot happen: that path does not read the cache the placeholder comes from.
- Status is polled without a partition parameter (the firmware's `GetSecurityStatus` doesn't take one), so on multi-partition panels the reported status is whatever the Tuxedo module itself reports; arm/disarm do target the configured partition.
- **The event stream follows the panel's current partition, and marks it nowhere.** The firmware sends a status frame only when the partition that changed is the one the panel is currently displaying, so every frame is about that partition and none of them carry a partition number at all. On a single-partition system - what this has been built and tested against - that is invisible and harmless. On a multi-partition one, changing the displayed partition at the touchscreen or in the panel's web UI makes the stream start reporting another partition's status to an entry configured for this one, with nothing in the data to reveal it. The 30-second poll and every arm/disarm still use the configured partition.
- **The panel serves one web session at a time.** A browser tab left open on the unit's web UI can make setup or polling fail to connect until it is closed.
- **How the panel is identified.** It reports no identifier of its own: no serial, no hostname and no MAC over its API (`Registration/AddDeviceMAC` enrolls a *client's* MAC, not the unit's, and no documented endpoint returns the unit's network configuration). The MAC therefore comes from the panel's DHCP lease, which Home Assistant watches anyway, and the config entry is keyed on it. A panel discovered from its lease has it immediately; a panel added by hand is keyed on its address until Home Assistant sees a lease for that address, and adopts the MAC then. An install that never sees a lease - routed, or on another VLAN, or a panel given a static address on the unit itself - stays identified by address, where changing the panel's IP does read as a different panel and has to be reconfigured by hand. Nothing here resolves a MAC by ARP any more: the integration ships no synchronous dependency and does no lookup of its own.
- Armed Instant is mapped to `armed_night`, the closest Home Assistant state to a Stay variant with no entry delay.
- **Discovery is DHCP only.** The unit answers nothing on mDNS or SSDP, so a panel that issues no DHCP lease - one given a static address on its own touchscreen, or one Home Assistant is routed away from - is never discovered and is added by hand. See "Discovery and moving addresses".
- Built against firmware `TUXW_V5.3.21.0_VA`. The docs list what differs on older firmware.

## Troubleshooting

| Symptom | Cause and fix |
|---|---|
| Setup says "Failed to connect" | The message ends with the reason: a connection or TLS error means Home Assistant cannot reach the address and port, or the panel's single web session is held by a browser tab; an HTTP status from the login page means the panel answered something this client did not expect. Close any tab open on the unit and retry; check under Advanced that the port and the HTTPS setting match the address that opens the panel in a browser (443 with HTTPS on, 80 off). If it persists, open an issue with the reason and the firmware version from the touchscreen's About page. |
| Reconfigure says "Failed to connect" | The new address, port, scheme or credentials did not answer. The entry has already been put back on its old settings and is running as it was before, so correct the form and submit it once more. It is not the entry itself getting in the way: whether it was polling or retrying, it is stood down for the moment the check takes. |
| Setup says "Invalid username or password" and they are right | Web access for that user was disabled, which a panel reset does. Re-enable it on the touchscreen under Setup -> Account, or use the Login settings page to set the credentials again. |
| Setup says the panel answered but the response could not be used | The login page came back without the challenge headers, or the key page was short: firmware this client does not know. The message names which. Open an issue with the firmware version from the touchscreen's About page. |
| The entity is unavailable and the API call was redirected to HTTPS | "Secured Web Server Access" is on and the entry uses HTTP. A repair notification offers to switch the entry over; see [Repairs](#repairs). Reconfiguring by hand with Use HTTPS on and port 443 does the same thing. |
| Home Assistant asks to re-authenticate | The panel rejected the stored web login. Enter the current username and password; the address and code are kept. Home Assistant has already stopped trying on its own, so nothing is being spent while the card waits - but each submission costs one login attempt against a panel that disables its web accounts after three, so submit the one you believe is right rather than a series of guesses. See [One login attempt, then it waits for you](#one-login-attempt-then-it-waits-for-you). |
| Re-authentication says the panel may have locked its web accounts | The credentials it accepted before are being refused now. Either the web password was changed at the keypad, or the accounts are already disabled - in which case no password is the right one until they are re-enabled at the touchscreen (Setup, then the account screen, re-enable web access, Enable All, Apply). On patched firmware the lockout clears itself after five minutes. |
| The entity is unavailable and the panel is up | Both sources are down: the event stream is not connected and the poll is failing or answering `Not available`. The log says so once per outage for each, and the entity comes back on the first real status without anything from you. |
| The entity is unavailable and the log says the ECP link is lost | The Tuxedo can no longer talk to the VISTA panel behind it, so it does not know the alarm's state and neither does Home Assistant. This is wiring or the panel, not Home Assistant or the network: check the ECP/keypad bus between the two, and whether the panel's own touchscreen still shows a live status. The event stream stays connected and keeps sending throughout - every frame just carries a "panel not talking" marker beside the last text the Tuxedo drew - which is why the entity goes unavailable rather than holding an armed or disarmed reading nothing can confirm. It comes back on its own within about half a minute of the link returning. |
| An automation armed or disarmed and nothing happened | If the ECP link is down the entity is unavailable, and Home Assistant's own service layer drops a call to an unavailable entity before this integration ever sees it. Nothing is sent to the panel and nothing is raised to the automation - the only trace is a core warning naming the entity as missing or unavailable. That is deliberate: an arm that cannot be confirmed is worse than one that visibly did not happen. Check the ECP row above. |
| The entity does not follow the keypad | Check `tuxedo_source` on the entity. `stream` means the panel is pushing changes and they should arrive in seconds. `poll` means the stream is not connected - the log says why, and a firmware without the endpoint says so once at setup - so changes wait for the 30-second read and can be masked by `Not available`. |
| The log says the panel has no push stream | That firmware does not serve the endpoint (it answers 404). Nothing is broken; the integration runs on the 30-second poll alone, with the `Not available` behaviour described in Known limitations. |
| Two entries for one panel | A repair notification names both entries. Remove one; the other adopts the panel's identity on the panel's next DHCP lease. See [Repairs](#repairs). |
| The panel moved to a new IP and stayed unavailable | The stored address is only corrected automatically where Home Assistant sees the panel's DHCP lease. On a routed install, or where the panel holds a static address and issues no lease, reconfigure the entry with the new address. |
| The panel is not discovered | Home Assistant only discovers it from a DHCP lease. Check that the panel is on DHCP rather than a static address set on its touchscreen, and that Home Assistant is on the same network segment. Add it by hand otherwise; it works exactly the same, it is just keyed on the address. |
| Arm or disarm fails with "Tuxedo Touch command failed" | The panel refused: usually a wrong keypad code or a faulted zone when arming away. The message carries the panel's own reason. |

```yaml
logger:
  logs:
    custom_components.tuxedo_touch: debug
```

Download diagnostics from the entry's menu for a report with the host, MAC, credentials and code redacted. It carries the panel's raw status strings, which source spelled them, and the stream's own account of itself: whether it is connected, whether the firmware answered 404 and has no stream at all, whether it stopped because the panel refused the credentials, the connection id the panel handed out, how many clients it thinks it has, how many frames have arrived, and how far a failing stream has backed off - beside the fallback poll's interval and last result. It also carries `ecp_link_down`, which is the one case where every other field reads healthy and the entity is unavailable anyway, `panel_offline` and `panel_offline_code` (whether the panel last reported itself not online, and the code it gave), and `keypad_display`, the console record the keypad display sensor is showing as it arrived. The two sources fail differently, so which one was speaking is the first thing to read, and the two terminal flags are what separate a stream that is reconnecting from one that has stopped on purpose.

## Development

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

Changes are recorded in [CHANGELOG.md](CHANGELOG.md).

## Quality scale

Built to Home Assistant's Integration Quality Scale, tracked rule by rule in [`quality_scale.yaml`](custom_components/tuxedo_touch/quality_scale.yaml) with a reason on every exemption. `tools/validate_local.py` checks the file against the pinned rule list, so a rule that is simply missing fails rather than reading as complete. The scale is a core-integration concept; a custom integration builds to the rules and is not scored.

## Links

| | |
|---|---|
| Panel API notes | [docs/tuxedo_touch_api_notes.md](docs/tuxedo_touch_api_notes.md) |
| Push stream evidence | [docs/push-stream-evidence.md](docs/push-stream-evidence.md) |
| Changes | [CHANGELOG.md](CHANGELOG.md) |
| Contributing | [Development](#development) |
| License | [LICENSE](LICENSE) |
