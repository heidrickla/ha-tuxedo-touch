# Configuration

Setup, reconfiguring, options, discovery, removal and the login rule. The short version is in the [README](../README.md#setup).

## Requirements in detail

- Home Assistant 2026.3 or newer. The integration's icon and logo ship in the repository and are served by Home Assistant from that release on. That is the only floor: DHCP discovery needs nothing newer.
- A Tuxedo Touch WIFI unit reachable on your LAN. Its DHCP lease is how Home Assistant discovers the panel and learns which unit it is talking to, so leaving the panel on DHCP, with a reservation if you want its address fixed, suits this integration better than a static address set on the unit itself. Where Home Assistant sees the lease it knows the panel's MAC and follows a changed address by itself, though polling stops for the gap between the lease changing and Home Assistant seeing the new one. An install routed or VLAN-separated from the panel sees no lease, is identified by address, and has to be corrected under Settings -> Devices & Services -> Configure. See [Known limitations](reference.md#known-limitations), "How the panel is identified".
- Its web login username and password (Settings on the touchscreen -> Login settings). This is different from the 4-digit keypad user code used to arm/disarm.
- The 4-digit keypad user code, stored at setup under Advanced (used as the default arm/disarm code) or entered each time from the Home Assistant UI/automations.

## Setup steps

The setup is one screen:

1. Connect to Tuxedo Touch: enter the panel's IP address and its web login username and password, and press Submit. A discovered panel does not ask for the address.
2. Home Assistant logs in to the panel once to check them, and the entry is created.

The Advanced section of that screen holds the port and HTTPS, a keypad code to store for automations, the partition and the tuxweb token; the defaults fit a stock single-partition panel. A failed check opens it, with what was typed kept.

Without the buttons: in HACS search for Honeywell Tuxedo Touch, download it and restart; then Settings, Devices & services, Add integration, Honeywell Tuxedo Touch.

If no discovered card appears (Home Assistant is routed away from the panel, or the panel holds a static address and issues no lease), add the panel by hand as above; see [Discovery](#discovery-and-moving-addresses).

![The Connect to Tuxedo Touch setup screen with the Advanced section collapsed](images/setup.png)

Setup asks for the panel's address and web login; port, HTTPS, keypad code, partition and tuxweb token wait in Advanced.

## Installation parameters

| Field | Where | Meaning |
|---|---|---|
| IP address | First screen | IP address or hostname of the Tuxedo Touch unit on your LAN. A discovered panel does not ask for this - the lease supplies it. |
| Web login username | First screen | The unit's web login username (touchscreen: Settings -> Login settings), not the keypad code. |
| Web login password | First screen | The unit's web login password. Masked; never shown again once stored. |
| Port | Advanced | The web server port on the unit. 443 with HTTPS enabled (the default state), 80 without. |
| Use HTTPS | Advanced | On by default. Required whenever "Secured Web Server Access" is enabled on the unit, which it is unless you turned it off. |
| Keypad user code | Advanced | Optional. The 4-digit user code used as the default for arm and disarm so automations and dashboards need not supply one. Masked; never shown again once stored. Leave it empty to be asked for a code on every arm and disarm. |
| Partition number | Advanced | The panel partition this entry controls. Default 1. Add the integration once per partition for a multi-partition panel. |
| tuxweb token | Advanced | Optional, and empty on stock firmware. Only for a panel running the tuxweb replacement web server: the token issued on the panel with `tuxweb --issue-token`. Masked; never shown again once stored. See [tuxweb, the replacement web server](firmware.md#tuxweb-the-replacement-web-server). |

Setup performs a real login against the panel before the entry is created, so a wrong password, an unreachable address or a panel that answered oddly is caught on the form with a message that says which. This is true of the discovered panel's form too: the address comes from the lease, everything else is asked for and checked the same way. On a panel running tuxweb the check is one token-gated status read instead of a login, and a wrong or missing token is named as such on the form.

On HTTPS (under Advanced): leave it enabled unless you have specifically disabled "Secured Web Server Access" in the unit's settings. The unit's command endpoints redirect to HTTPS regardless of the scheme you request whenever that setting is on, so mixing an HTTP login with HTTPS-only commands would silently break arming and disarming. The integration detects the redirect and raises a repair notification that switches the entry over for you. See [tuxedo_touch_api_notes.md](tuxedo_touch_api_notes.md) for the full writeup.

## Reconfiguring

Settings -> Devices & Services -> Honeywell Tuxedo Touch -> Reconfigure changes the address, port, scheme, credentials, keypad code or partition. The password and keypad code fields come up empty; leaving them empty keeps the stored values. The entry keeps the panel identity it already has - a reconfigure moves an entry, it never turns it into a different panel - and its title follows the new address unless you renamed the entry. The only settings outside this form are the two push-source options below, and they are empty in the supported configuration.

The panel answers one client at a time, so the form takes care not to compete with the polling it is reconfiguring. Changing only the keypad code or the partition contacts the panel not at all: nothing the login depends on has changed, and the entry is already proof that what it does depend on works. Changing the address, port, scheme, username or password does need a login, so the entry is stood down for the moment that check takes and set up again straight afterwards - on the new settings if they worked, on the old ones if they did not. That applies to an entry that is retrying as much as to one that is polling: the state you most often reconfigure from is a panel that has moved, and a retry on the clock logs into the panel just as a poll does. Without this, the check competes with the entry for the panel's only connection, and contention on this unit is a hang rather than a refusal: the form waits out its timeout and reports "Failed to connect" about a panel that is perfectly well.

Standing the entry down stops it starting new work, and the check then takes over the connection it was using rather than opening a second one: every request this integration makes goes out on the same key in Home Assistant's connection pool, so a socket left idle by the poller is the socket the check picks up. That matters because the unit counts connections, not sessions - a second one is accepted and then answered with silence.

When the panel starts refusing the stored credentials, Home Assistant stops polling and asks for them again rather than re-running the login handshake against doomed credentials every thirty seconds.

## Configuration parameters

Settings, then Devices & services, then Configure on the Tuxedo Touch entry. Both fields are empty by default and that is the supported configuration: the panel serves its own push stream and neither parameter applies. Saving the form reloads the entry, so a change takes effect immediately rather than at the next restart.

| Parameter | Accepts | Default |
|---|---|---|
| `push_url` | Full https URL of a relay that serves the push stream, including the path, for example `https://relay.example:8081/SimpleDebugger.interface/G.`. No user name or password in it | empty, meaning the panel |
| `push_token` | A credential the relay expects, required with `push_url`. Sent both as an `Authorization: Bearer` header and as a `tuxweb_token` cookie, because a relay may gate on either. The form never shows the stored token; blank keeps it | empty |

Clear `push_url` to take the stream from the panel again; that clears the token too. A blank is stored as absent, not as an empty string.

Only the stream moves. Login and every command still go to the panel, and that is a constraint rather than a simplification. The panel answers `302` to https on the REST namespace when it is addressed over plain HTTP, whatever credentials are presented, so commands cannot be redirected; and it binds a session to the address that created it, so a consumer that logged in against the panel has to keep talking to the panel for everything else. A half-redirected setup presents as a random logout.

A relay receives the push token and nothing of the panel's: no session cookie, no tuxweb token, and opening the relay stream spends no panel login. Nothing else moves: the relay cannot arm or disarm anything, because commands never leave the panel, and a relay-fed entity goes unavailable when the panel's own poll stops answering rather than coasting on forwarded state.

A relay's URL must be https, with a certificate this Home Assistant trusts. An entry holding a relay URL that is not https keeps the stream closed and runs on the status poll until the URL is changed.

Why a relay is worth having at all: firmware that gates the push path on a session needs one, and a relay can hold a single upstream subscription and fan it out. That matters to the panel rather than to throughput, because every registration makes it flush its reply queue, so one subscriber costs it less than three.

## Discovery and moving addresses

The panel announces nothing on mDNS or SSDP, but it is a DHCP client and its lease is distinctive: the unit's network interface uses Resideo's `00:D0:2D` OUI and it puts `Tux` followed by the twelve hex digits of its own MAC in the lease hostname - for example `Tux00D02D000001`. The manifest matches on both together, so another vendor's device is never offered as a Tuxedo panel.

A panel you have not added shows up under Settings -> Devices & Services as a discovered device. Opening it asks only for what a lease cannot say: the web login username and password, with the keypad code, the partition, the port and the HTTPS toggle under Advanced in case you store a code, use another partition or turned "Secured Web Server Access" off. The integration logs in to the panel before creating the entry, exactly as the manual form does, and keys the entry on the MAC the lease carried.

A second partition is added by hand. Discovery offers a panel once. As soon as one entry carries the panel's MAC, later leases from it are treated as a move rather than a new device, so the discovered card does not come back for partition 2. Add it with Settings -> Devices & Services -> Add integration -> Honeywell Tuxedo Touch, giving the same address and, under Advanced, the other partition number; the next lease Home Assistant sees for that address hands the new entry the panel's MAC, and from then on both entries move together.

A panel you ignore stays ignored. Dismissing the discovered card with Ignore keeps Home Assistant from raising it again, however often the panel renews its lease. Undo it with Settings -> Devices & Services -> the three-dot menu -> Show ignored integrations.

A panel that moves is followed automatically. Home Assistant hands over the new lease, the stored address is corrected on every entry for that panel - one per partition - and the integration reloads. The entry's title follows the new address unless you renamed the entry. An entry you added by hand was keyed on its address; the first lease Home Assistant sees for that address gives it the panel's MAC instead, and from then on it moves with the panel too.

All of this needs Home Assistant to see the lease, which means it is on the panel's own network segment. A routed or VLAN-separated install is identified by address and has to be corrected by hand - see "How the panel is identified" under [Known limitations](reference.md#known-limitations).

## Removing it

Settings -> Devices & Services -> Honeywell Tuxedo Touch -> the entry's menu -> Delete. That removes the entry, its device, its entity and any repair notification it raised. Nothing is written to the panel at any point, so there is nothing to undo on the unit; the web login account you used stays as it was.

## One login attempt, then it waits for you

Home Assistant makes at most one automatic login attempt per set of credentials, and then stops until you give it different ones. Not one per poll, not one per stream reconnect and not one per restart: one, for the life of those credentials.

The panel counts failed web logins and acts on the count. On unpatched firmware three failed logins disable every web account it has - permanently, with no timeout and no self-clear. The only way back is at the unit: Setup, then the account screen, re-enable web access, Enable All, Apply. Patched firmware allows five and clears itself after five minutes, and the panel publishes its version nowhere a client can read, so this integration behaves as though every panel is the unforgiving kind.

A longer retry interval would not do instead. Anything that retries automatically reaches three eventually; only stopping avoids it. So when the panel refuses the stored credentials - a web password changed at the keypad, an account disabled - on a poll, an arm, a disarm or the event stream, the poll stops, the event stream stops rather than backing off, the refusal is written on the config entry at once so a restart or reload spends nothing either, and Home Assistant asks you.

At the keyboard that means:

- Submitting the credentials that are already stored is answered without asking the panel. They are the ones it has refused, so sending them again would cost an attempt and learn nothing.
- Each different username or password you submit costs exactly one attempt. Type the one you believe is right rather than working through a list.
- Reconfigure works as a way back too, on the same terms: it probes once when you change something the login depends on, and a probe the panel accepts clears the entry's refused state. Changing only the partition or the keypad code probes nothing and changes nothing here.
- If you restored the *same* password at the panel, neither form will re-test it - by design, since it is the one the panel refused. Delete the entry and add it again, which logs in once as any new entry does.
- If the panel refuses credentials you are sure of, its web accounts are most likely disabled already. Re-enable web access at the touchscreen. Waiting five minutes and trying once more helps only on patched firmware, where the lockout clears itself.
