# M1: Bootloader unlock

Date: 2026-12-23. The owner did every step on the phone. Nothing was flashed.

**Unlocking erases all data.** Flashing custom images later (not the unlock
itself, on this phone) is expected to trip the Knox warranty bit permanently.

Claims are marked **[device]** (read over adb), **[owner]** (read by the owner in
Download mode), **[source]** or **[assumption]**.

## Before

- Files, app data and 2FA codes backed up; Google and Samsung accounts removed.
- SIM and SD card out, battery at about 55%.

## Steps

1. Allow **OEM unlocking** in Developer options.
2. Power off, hold Volume Up + Volume Down, and plug in a USB cable to a PC.
3. On the warning screen, a **short** press of Volume Up only opens Download mode.
   A **long** press opens the unlock screen. Confirm there with Volume Up.
4. The phone erases itself and restarts.
5. Connect to the internet during setup, then check Download mode again.

To leave Download mode, hold Volume Down + Power for about 10 seconds.

## Result

| Check | Before | After | Basis |
|---|---|---|---|
| `ro.boot.flash.locked` | 1 | 0 | [device] |
| `ro.boot.vbmeta.device_state` | locked | unlocked | [device] |
| `ro.boot.verifiedbootstate` | green | orange | [device] |
| `ro.boot.warranty_bit` | 0 | 0 | [device] |
| Firmware | A125FXXS6CXJ5 | unchanged | [device] |
| OEM LOCK | ON (U) | as expected for unlocked | [owner] |
| KG STATE | not shown | Checking | [owner] |
| WARRANTY VOID | 0x0 | 0x0 | [owner] |
| CURRENT BINARY | Samsung Official | Samsung Official | [owner] |
| RP SWREV | B6 NS6 K6 S6 | B6 NS6 K6 S6 | [owner] |

- KG STATE only appeared after the unlock. `Checking` counts as unlocked in
  [Magisk's Samsung guide](https://topjohnwu.github.io/Magisk/install.html)
  [source]. Stop if it shows `Prenormal`, `Active` or `Locked`.
- RP SWREV is the rollback level: firmware below revision 6 must not be flashed.

## Undo

Relocking is only safe with complete, unmodified stock firmware installed, and
it is expected to erase the phone again [assumption, not tested].
