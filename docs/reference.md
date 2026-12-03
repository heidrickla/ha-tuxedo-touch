# Reference

Entities, states, attributes, repairs and examples.

## Supported functions

One `alarm_control_panel` entity per configured partition, named Partition N under the device Honeywell Tuxedo Touch. A new entity gets the entity id `alarm_control_panel.honeywell_tuxedo_touch_partition_1`; an entity already in the registry keeps the entity id it has.

| Panel status (`tuxedo_status` attribute) | Entity state |
|---|---|
| Ready To Arm, Ready Fault, Not Ready, Not Ready Fault | `disarmed` |
| Armed Stay, Armed Stay Fault | `armed_home` |
| Armed Away, Armed Away Fault | `armed_away` |
| Armed Night, Armed Night Fault, Armed Instant, Armed Instant Fault | `armed_night` |
| `NN  Secs Remaining` (exit delay) | `arming` |
| Entry Delay Active | `pending` |
| Not Ready Alarm, Armed Stay Alarm, Armed Away Alarm, Armed Night Alarm, Armed Instant Alarm | `triggered` |
| `Not available` | `unavailable` - the panel's status cache was empty, and only the 30 s poll can ever see this; see [How it updates](how-it-works.md#how-it-updates) |
| Anything else | `unknown` |

The table applies to whichever of the two sources in [How it updates](how-it-works.md#how-it-updates) reported the state. The armed spellings are the ones the 30 s poll returns. A streamed text the table does not hold settles nothing: the stream still says whether the partition is armed, and the poll is let through to name the mode, so the state stays right at the poll's granularity.

Commands are the alarm panel domain's own actions: `alarm_control_panel.alarm_arm_home` (Stay), `alarm_arm_away`, `alarm_arm_night` and `alarm_disarm`. Each takes an optional `code` of digits only; without one the keypad code stored at setup is used. A code holding anything but digits is refused before a request is built. There are no actions, triggers or conditions of this integration's own.

The entity carries four attributes:

| Attribute | What it is |
|---|---|
| `tuxedo_status` | the panel's own status string, as reported |
| `tuxedo_color` | the colour the panel showed it in: `green`, `red` or `yellow`, lower case whichever source reported it (the poll's own word is `Green`, and is lower-cased on the way in) |
| `tuxedo_source` | where it came from: `stream` (the panel pushed it), `poll` (the 30 s status read) or `assumed` (a command the panel accepted but neither source reported) |
| `arming_seconds_remaining` | seconds left of the exit delay while the state is `arming`, `null` otherwise |

### The keypad display

`sensor.honeywell_tuxedo_touch_keypad_display`, a diagnostic entity under the same device, shows the panel's own two-line keypad LCD as the event stream carries it. It is the one place the panel says which zone is faulted by name, and the `Check`, bypass, trouble and AC-loss text nothing else exposes. The state is the two lines joined with a single space, whitespace collapsed - `****DISARMED**** Ready to Arm`, say - and the attributes are `line_1` and `line_2` as the panel drew them and `raw`, the record as it arrived. A state longer than Home Assistant's 255-character limit is cut, with the full text still in the attributes.

During an arm:

- During an exit delay the LCD repaints every ~2 s (`May Exit Now  60`, then 58, 56 ...), so the sensor changes state at that rate for the length of the delay. That is normal and bounded. If the recorder churn bothers you the answer is a recorder `exclude` for this entity, not a slower sensor: a dropped repaint is a wrong display.
- The LCD's countdown and the alarm entity's are different numbers, by design. The LCD shows a 60-second "exit now" window while the status frame counts the whole exit delay, so the two disagree throughout arming. `arming_seconds_remaining` is the countdown; this sensor is the panel's words. Do not derive one from the other.

The sensor is `unavailable` whenever the stream is down - the text has no other source, so a line from before a drop is a line nothing is vouching for - and `unknown` from the moment the stream is back until the panel next draws. On stock firmware the panel sends its display only while someone has its own `/console.html` page open, so there the sensor mostly reads `unknown`; tuxweb holds that mode on.

### The ECP link

`binary_sensor.honeywell_tuxedo_touch_ecp_link`, a diagnostic `problem` sensor under the same device, is `on` for as long as the Tuxedo says it has lost its ECP link to the VISTA panel behind it - the condition that takes the alarm entity `unavailable` (see [Troubleshooting](troubleshooting.md)). An unavailable alarm entity is not something an automation can notify on; this is. It is `unavailable` while the stream is down, because the stream is the only thing that can see the link, and on a relay-fed entry also while the panel's own poll is failing.

It exists only on tuxweb, which declares the `panel_link_state` capability. The same marker does arrive on stock firmware, as a side effect of the vendor's producer, and the integration acts on it there too - but nothing on stock promises it, and a problem sensor reading `off` because the promise was never made would look exactly like one reading `off` because the link is fine. The diagnostics download reports `ecp_link_down` on every firmware.

The link-down marker is the `-1` status code the Tuxedo's own status producer writes when it cannot hear the panel. On tuxweb the sensor needs firmware v16 or later, which prints that code signed.

### The panel's own online state

`binary_sensor.honeywell_tuxedo_touch_panel_offline`, a second diagnostic `problem` sensor, is `on` while the VISTA reports itself as not online - the panel answering the Tuxedo's status poll with its busy, downloading or offline state - and `off` once it reports online again. This is a different fact from the ECP link: that sensor says whether the Tuxedo can *hear* the panel, this one what the panel *says about itself*, and the firmware sets the two independently, so a panel can be talking and offline, or silent and, as far as anyone last knew, online. An automation that wants "the alarm is not fully in service" watches both. While it is `on`, the `panel_online_status` attribute carries the panel's own code (`2`..`4`, or `-1` when the link is down at the same time), and the alarm entity keeps following the status text, which is the panel's real prompt.

It exists on both firmwares: the record it reads is the vendor's own producer, put on the wire by stock and by tuxweb alike, so there is no promise to gate on. Like the link sensor it is `unavailable` while the stream is down. On tuxweb it needs firmware v16 or later, which relays the record.

## Use cases

- Arm away when the last person leaves and disarm when the first arrives, with the keypad code stored so automations need not carry it.
- Arm home at bedtime from a dashboard tile or a voice assistant, and be told if the panel refused because a zone was faulted.
- Notify a phone when the panel goes into alarm, from a Tuxedo that has no keypad bus interface (Envisalink or similar) attached.
- Keep the Tuxedo's lighting, thermostat and lock features out of Home Assistant while still owning the alarm from it - only security is implemented here.
- Count the exit delay down on a dashboard, or hold a "leaving the house" scene until `arming_seconds_remaining` reaches zero - the panel pushes it once a second.

## Repairs

Six conditions cannot be cleared by retrying, so they arrive as repair notifications under Settings -> System -> Repairs rather than as log lines.

| Notification | What it does |
|---|---|
| Tuxedo Touch needs HTTPS | The panel redirected the API to HTTPS because "Secured Web Server Access" is on. Opening the notification and submitting turns on Use HTTPS for that entry, moves port 80 to 443 (any other port is left as you set it) and reloads the integration. |
| Two Tuxedo Touch entries reach one panel | Two entries reach the same panel and partition - by different addresses, or by the same address on ports 80 and 443 - so only one of them can hold the panel's identity. The notification names both entries; remove whichever you do not want and the other adopts the panel's MAC on the panel's next DHCP lease. |
| Tuxedo Touch presents a certificate this entry does not trust | A tuxweb panel presented a certificate that the certificate authority stored for the entry did not issue. Opening the notification shows the authority the panel presents now and its fingerprint; submitting trusts it and reloads the integration, or, for a panel back on stock firmware, removes the stored authority. See [HTTPS](firmware.md#https). |
| Tuxedo Touch (...) runs the updated firmware, and its certificate can be trusted | An entry set up on stock firmware found the panel running tuxweb, and the certificate authority the panel presents verifies its certificate. Opening the notification shows the authority and its fingerprint, and asks for a tuxweb token if the entry has none; submitting stores the authority and reloads the integration, after which every connection is verified. See [HTTPS](firmware.md#https). |
| Tuxedo Touch could not renew the panel's certificate | Home Assistant tried to renew the certificate it issued to the panel - because the panel's address changed or its certificate expires within 30 days - and the panel refused it or could not be reached. The notification names the reason. After a refusal nothing is sent again on its own, across restarts too. Put the cause right, then open the notification and submit it, which reloads the entry and asks the panel once more; Renew certificate on the panel's device does the same while the entry is loaded. See [The panel's certificate, issued by Home Assistant](firmware.md#the-panels-certificate-issued-by-home-assistant). |
| Tuxedo Touch is refusing the stored credentials | Credentials that used to work are being refused, most often because the web password was changed at the keypad. It stands beside the re-authentication card and carries what the card has no room for: that Home Assistant has stopped trying deliberately, and that guessing is itself the danger. See [One login attempt, then it waits for you](configuration.md#one-login-attempt-then-it-waits-for-you). |

They disappear on their own when the condition goes - including when you fix the panel's HTTPS setting from the touchscreen instead, or re-authenticate successfully - and when the entry is deleted.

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

## Known limitations

- Only security arm/disarm/status is implemented. The panel's API also exposes lighting, thermostat, door lock, scene, and garage door control, which this integration does not implement.
- The event stream carries the alarm state and nothing else. Zone-level detail and the event log are not obtainable from this panel over HTTP by any route: there is no zone endpoint, the configuration files are not served, and the one command that would report zones is accepted and answered by nothing. For zones, use an ECP-bus integration (Envisalink, esphome-vistaECP) on the same panel.
- The status feed can still go quiet on firmware without the stream. While the poll is the only source and the panel answers `Not available`, it is reporting no status at all, so the entity is `unavailable`: it cannot see changes made at the physical keypad, and because Home Assistant skips unavailable entities in service calls, it cannot be armed or disarmed from Home Assistant either until a real status arrives. The panel's own touchscreen is unaffected throughout - the command path and the status-reporting path fail independently on this firmware. On firmware that has the event stream this cannot happen: that path does not read the cache the placeholder comes from.
- Status is polled without a partition parameter (the firmware's `GetSecurityStatus` doesn't take one), so on multi-partition panels the reported status is whatever the Tuxedo module itself reports; arm/disarm do target the configured partition.
- The event stream follows the panel's current partition, and marks it nowhere. The firmware sends a status frame only when the partition that changed is the one the panel is currently displaying, so every frame is about that partition and none of them carry a partition number at all. On a single-partition system that is invisible and harmless. On a multi-partition one, changing the displayed partition at the touchscreen or in the panel's web UI makes the stream start reporting another partition's status to an entry configured for this one, with nothing in the data to reveal it. The 30-second poll and every arm/disarm still use the configured partition.
- The panel serves one web session at a time. A browser tab left open on the unit's web UI can make setup or polling fail to connect until it is closed.
- How the panel is identified. It reports no identifier of its own: no serial, no hostname and no MAC over its API (`Registration/AddDeviceMAC` enrolls a *client's* MAC, not the unit's, and no documented endpoint returns the unit's network configuration). The MAC therefore comes from the panel's DHCP lease, which Home Assistant watches anyway, and the config entry is keyed on it. A panel discovered from its lease has it immediately; a panel added by hand is keyed on its address until Home Assistant sees a lease for that address, and adopts the MAC then. An install that never sees a lease - routed, or on another VLAN, or a panel given a static address on the unit itself - stays identified by address, where changing the panel's IP does read as a different panel and has to be reconfigured by hand. The integration resolves no MAC by ARP: it ships no synchronous dependency and does no lookup of its own.
- Armed Instant is mapped to `armed_night`, the closest Home Assistant state to a Stay variant with no entry delay.
- Discovery is DHCP only. The unit answers nothing on mDNS or SSDP, so a panel that issues no DHCP lease - one given a static address on its own touchscreen, or one Home Assistant is routed away from - is never discovered and is added by hand. See [Discovery and moving addresses](configuration.md#discovery-and-moving-addresses).
- Built against firmware `TUXW_V5.3.21.0_VA`. [Firmware](firmware.md) lists what differs between firmwares.
