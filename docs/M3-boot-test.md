# M3: GO / NO-GO for a modified boot image

Date: 2026-12-23. The owner ran every flash. Full per-flash records, with hashes
and sizes, are in [LOG.md](../LOG.md), flashes 2 to 8.

Claims are **[device]** (read over adb or from the phone's own bootloader log),
**[source]** (read from the firmware) or **[forum]** (community reports, unverified).

## Result: NO-GO for a custom kernel by the means this project allows

- An altered `vbmeta` (AVB verification off) boots, as long as KnoxGuard is
  satisfied. [device]
- Any change to `boot`, even one byte in unused padding, causes a restart loop.
  [device]
- So Samsung's own kernel can run with verification off, but a **custom** kernel
  cannot be booted without methods this project forbids.

## Why

The phone's `boot` partition carries an inner Samsung signature (SignerVer02) that
the bootloader (`lk`) checks before Android Verified Boot. The phone's saved boot
log shows `SECURE : Signature verification succeed (boot)` on the stock image and
`failed (vbmeta)` on the altered one. [device] A community diagnosis for this exact
model says the same: the inner signature is checked by BROM then preloader then
`lk`, and a failure there reboots the device; only a patched `lk` or a test-point
BROM exploit gets past it. [forum]

Both of those break this project's safety rules (never write `lk`, never open the
phone), so they were not attempted.

## What this rules in and out

- Out: custom kernel (old M4, M8), custom recovery, a Linux image that needs its
  own `boot`.
- Still open: a GSI such as LineageOS, which keeps Samsung's `boot` and only
  replaces parts of `super`. Verification of the dynamic partitions is already off
  after the `vbmeta` step. Not yet tested on this phone; a DSU GSI attempt by
  another A125F owner bootlooped. [forum]

## Practical notes for other A12 owners

- A modified phone only starts while KG STATE is `Checking` (or `Completed` /
  `Broken`). After a factory reset, connect to the internet before rebooting, or
  KnoxGuard can fall back to `Prenormal` and the phone refuses to start. [device]
- Returning to stock `boot` and `vbmeta` recovers the phone every time; the
  bootloader stays unlocked. [device]
- The phone exposes its bootloader log to adb without root:
  `adb shell dumpsys dropbox` lists tags, `--print <tag>` prints one. These
  contain device identifiers; do not publish them whole.
