# Firmware, tuxweb and HTTPS

## Supported devices

| Device | Notes |
|---|---|
| Honeywell Tuxedo Touch WIFI (TUXWIFIS, TUXWIFIW) | Built against firmware `TUXW_V5.3.21.0_VA`. |
| Tuxedo Touch on ~V4.x firmware | Outside the supported range: the integration is built against V5.x and always logs in first. |

The panel behind the Tuxedo (a VISTA-series control) is not addressed directly; the Tuxedo's own web API is the only thing spoken to.

## Firmware differences

Everything this integration does works on stock Honeywell firmware, and that is the only assumption it makes. Nothing here requires a modified panel.

The panel has no version, model or firmware endpoint of any kind — confirmed from the vendor's own `script/tuxapi.js`, where the whole API surface is enumerated. The firmware string is readable only on the unit's own screen. So this integration cannot tell a stock panel from a patched vendor build, and therefore assumes the strictest case in every instance where behaviour differs.

| Behaviour | Stock firmware | Modified firmware |
|---|---|---|
| Failed web logins | Three disable every web account, permanently, with no timeout. Recovery needs someone at the touchscreen: account setup, Enable All, Apply. | Some builds allow five and clear themselves after five minutes. |
| What this integration does | Spends one automatic login attempt per credential set and then waits for you — see [One login attempt, then it waits for you](configuration.md#one-login-attempt-then-it-waits-for-you). | Identical. The safe behaviour is the same behaviour, so no detection is needed. |

That table has one row because one row is all that differs between stock and a patched vendor build. It exists so the pattern is established: if a capability needs a firmware this integration cannot detect, it is documented here as unavailable on stock rather than assumed present. Any such capability has to be optional, detected before use, and absent without complaint — probing an unknown endpoint to find out what a panel does with it is not something this integration will do on someone else's alarm.

### tuxweb, the replacement web server

The one question the integration does ask is `GET /system_http_api/API_REV01/GetCapabilities`, once, when an entry is set up. Stock firmware answers it with its ordinary 404 for an unknown endpoint (measured, and permanent), and nothing else changes: the endpoint needs no session, no login is spent on the question, and the entry runs on the stock contract. A panel running tuxweb — the replacement panel web server developed alongside this integration — answers 200 with a JSON body whose `capabilities` list is the only thing branched on; the `firmware` and `contract` fields in it are for people, and a capability string this integration does not know is ignored. A panel that cannot be reached at all fails the question the way it would fail a poll: a setup retry, with nothing remembered from a connection that never happened.

On tuxweb the same paths carry a simpler contract, and the client keeps a second path for it beside the stock one rather than papering over the difference:

| | Stock firmware | tuxweb |
|---|---|---|
| Authentication | Challenge/HMAC login, a per-session AES key, `authtoken` and `identity` headers, a session cookie | A pre-shared bearer token, issued on the panel with `tuxweb --issue-token <label>` (64 hex characters) and sent as `Authorization: Bearer`. No login page, no key page, no AES. |
| Event stream | Same path and frames, on the session cookie | Same path, byte-identical frames, on the bearer token |
| Arm and disarm reply | 200 means the command was *sent*; what the panel did arrives on the stream | 200 means the panel *acted* (its state flipped); 504 means sent and not confirmed within eight seconds, which fails the call rather than leaving a state assumed |
| Status read | The ECP-fed cache, which can answer `Not available` | The live state model the stream is fed from, carrying the armed flag |
| A refused credential | Counts towards the three-strike lockout above; the integration stops and asks you | A 401. Nothing is counted and nothing locks, so the integration asks you for the current token and records no lockout |

Issuing or revoking a token takes effect at once on tuxweb from firmware v17, and at tuxweb's next start on earlier builds.

The token goes in the tuxweb token field, optional on every form and blank on every stock panel. Which of the two contracts a panel speaks comes from asking it, not from whether a token was typed: a token given to a stock panel is stored and not used, and a tuxweb panel given none is asked for one on the re-authentication card rather than failing to connect. The diagnostics download says which contract an entry is on (`firmware`) and what the panel declared (`capabilities`); the token itself is redacted like the password.

Stock is the default, and the answer is re-checked when it stops fitting. The question is asked once at setup and the answer kept, with one exception: a refusal that is consistent with tuxweb no longer being there - a 401 on the token, the stream redirected to a login page, or a tuxweb path answering 404 - is asked about once more before it is believed, with the same GET and under the same rules (no session, no login, and a connection failure raised rather than read as an answer). A panel still declaring its capability list makes the refusal real, and it is reported exactly as above. A panel declaring none has gone back to stock under a running entry, and the entry talks to it as stock from its next request, with one warning in the log and no re-authentication card - the panel said nothing about the web credentials the entry also holds. One re-check per refusal and never a retry of the refused request, so a panel refusing a genuinely bad token cannot put the integration in a loop of questions; a stock entry is never re-asked, because a stock 401 is a session to renew; and a panel moving *to* tuxweb still takes a reload of the entry.

### HTTPS

With Use HTTPS on, how the connection is made follows the firmware.

- Stock firmware: the integration connects the way the panel's built-in certificate and TLS stack require.
- tuxweb: the first time the integration reaches the panel, it takes the certificate authority the panel presents and keeps it only after a second request verifies the panel's certificate against it, host name included. From then on every connection to that panel - status, commands and the event stream - is verified against that authority, and nothing falls back to an unverified connection. A new entry stores the authority when it is created, with nothing to enter.
- After a firmware update: an entry set up while the panel ran stock firmware stores no authority on its own. When it finds the panel running tuxweb - on its next start, or when the panel answers again after the update's restart - it checks the authority the panel presents the same way and raises the Tuxedo Touch (...) runs the updated firmware, and its certificate can be trusted repair, and goes on connecting as before until it is accepted. Opening it shows the authority's subject, issuer and SHA-256 fingerprint and when the panel's certificate expires; submitting stores the authority and reloads the entry, which from then on verifies every connection. A reconfigure or reauthentication does not store the authority either; only this repair does. An entry with no tuxweb token is asked for one on the same form. A panel whose certificate does not verify against the authority it presents raises no repair.
- A changed certificate: if the panel later presents a certificate that authority did not issue, its status, commands and event stream stop, no login is sent, and the entry raises the Tuxedo Touch presents a certificate this entry does not trust repair. Opening it shows the certificate authority the panel presents now - subject, issuer, SHA-256 fingerprint - and when the panel's certificate expires; submitting stores the new authority and reloads the entry. If the panel has gone back to stock firmware, the repair offers to remove the stored authority instead.

The diagnostics download reports `tls` as `verified`, `legacy` (stock firmware, or a tuxweb panel whose certificate could not be verified against the authority it presents) or `plain` (HTTP), and with a stored authority its subject and SHA-256 fingerprint. `trust_pending` is true while the firmware-update repair is waiting to be accepted.

### The panel's certificate, issued by Home Assistant

A panel running tuxweb over HTTPS that declares the `certificate_install` capability can be given its certificate by Home Assistant, with no commands to run. On stock firmware, over plain HTTP, or on a tuxweb panel that does not declare the capability, none of this appears and nothing changes.

- The button: the panel's device gets a Renew certificate button, under its configuration entities. Pressing it has Home Assistant issue the panel a new certificate and install it: the first time, Home Assistant creates a certificate authority for this entry and keeps it, and every later certificate comes from the same authority. The certificate names the panel's address and lasts 397 days; its private key goes to the panel once and is not kept. The entry then trusts the new authority and reloads, and every connection is verified against it. The button works only once the entry verifies the panel (see above), because the new key is sent on that connection. The authority is stored before the certificate is sent, and every connection already trusts it beside the one pinned, so the panel's next certificate verifies even if its answer is lost on the way, and the next press uses the same authority. If the panel refuses the certificate, the error names the reason - for example `tls_not_configured`, `key_mismatch` or `write_failed` - and the panel keeps its certificate and the entry its pin.
- Who can press it: The button refuses a signed-in user who is not an administrator; an automation or script can press it. All it does is replace the panel's own certificate with a new one from the same authority.
- Automatic renewal: Home Assistant renews the certificate by itself when the panel's address changes (DHCP discovery or a reconfigure) and the panel still presents the certificate it issued for the old address, and when the certificate the panel presents expires within 30 days. A certificate Home Assistant issued that has already expired is renewed the same way, when the entry starts or by the daily check; as for a move, the new certificate and key go only over a connection to that exact certificate, so the panel has to prove it holds that certificate's key and only its name and dates are not compared. The expiry is checked when the entry starts and then once a day, never on every poll. A renewal that fails logs one warning and raises the Tuxedo Touch could not renew the panel's certificate repair, which says why; after the panel refuses a certificate, Home Assistant does not send it one again by itself, across restarts too: an entry that cannot start keeps retrying, but only reads the panel's certificate. Submitting the repair tries again whether or not the entry is loaded, and so does pressing Renew certificate while it is. The refusal also ends when the daily check finds no renewal due. The repair goes away when a renewal succeeds, when the panel no longer declares `certificate_install`, when the daily check finds the certificate needs no renewal, and with the entry.
- Trusting it on a computer: once Home Assistant has created the entry's authority, the entry's options (the Configure button) offer Trust the panel on a computer. It shows the authority's subject and SHA-256 fingerprint and a link to download it, valid for five minutes and only for an administrator. On Windows, open the downloaded file, choose Install Certificate and place it in Trusted Root Certification Authorities. On macOS, open it in Keychain Access and set it to Always Trust. Firefox keeps its own list: import the file in its certificate settings, under Authorities. Closing the form changes nothing.

The diagnostics download reports `certificate_install` (whether the panel declared it), `ca_issued_by_home_assistant`, the authority's subject and fingerprint under `home_assistant_ca`, and `cert_not_after`. The authority's private key is never in it.
