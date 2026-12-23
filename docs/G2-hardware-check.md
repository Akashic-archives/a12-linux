# G2: Hardware on LineageOS 19.1

Date: 2026-12-23. System: the DSU installation from [G1](G1-lineage-dsu.md), with the
touch fix. **[owner]** means tried by hand, **[device]** means read over adb.

| Part | Result |
|---|---|
| Touch after 30 minutes locked | working [owner] |
| Wi-Fi | working, 43.7 Mbps [owner] |
| Speaker and microphone | working [owner] |
| Main rear camera, front camera, flash | working [owner] |
| Other rear cameras | not offered: Android sees 1 rear and 2 front entries [device] |
| Fingerprint | working [owner] |
| Buttons, rotation | working [owner] |
| Brightness | working, seems a little lower than Samsung's [owner]; it was already at the maximum, with automatic brightness off [device] |
| Battery while locked | 83% to 82% in 30 minutes, with the Always-On fix active [owner] |
| App crashes | none logged [device] |
| GPS | working well while standing still, tested after [G3](G3-super-install.md) [owner]; not tested while moving |
| Bluetooth audio, headphone jack | not tested yet |
| Calls, mobile data | not tested, no SIM |

Notes:

- The owner finds it clearly smoother than Samsung's Android. This was not measured.
- Android believes the battery holds 1000 mAh [device]. That looks like a generic
  default, so do not trust its battery estimates.
- Google Maps did not open in the built-in browser. The cause was not found.
- Settings still to try, in Phh Treble Settings: exposing the extra cameras, and the
  alternative backlight options.
