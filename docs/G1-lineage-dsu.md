# G1: LineageOS on the SM-A125F without replacing Android

Date: 2026-12-23. The owner ran every command that writes to the phone.
**Result: LineageOS 19.1 (Android 12L) starts and touch works**, on bootloader
revision 6, without opening the phone and without a custom kernel.

Claims are **[device]**, **[owner]**, **[source]** or **[forum]** (not verified).

DSU (Dynamic System Updates) is Android's own way to try another system. It is stored
in `userdata`. Samsung's Android stays installed.

## State of the phone

- Stock A125FXXS6CXJ5 firmware with stock `boot`
- Bootloader unlocked ([M1](M1-bootloader-unlock.md)), KG STATE `Checking`
- `vbmeta` with verification turned off ([M3](M3-boot-test.md)). We did not test
  whether DSU also works with the stock `vbmeta`. This step trips Knox permanently.

## Install

Image: `lineage-19.1-20250606-UNOFFICIAL-arm64_bvN.img.gz` by AndyYan, from
<https://sourceforge.net/projects/andyyan-gsi/files/lineage-19.x/>. Hashes are in
[LOG.md](../LOG.md), DSU 1.

    adb push lineage-19.1-20250606-UNOFFICIAL-arm64_bvN.img.gz \
      /storage/emulated/0/Download/lineage.gz

    adb shell am start-activity \
      -n com.android.dynsystem/com.android.dynsystem.VerificationActivity \
      -a android.os.image.action.START_INSTALL \
      -d file:///storage/emulated/0/Download/lineage.gz \
      --el KEY_SYSTEM_SIZE 2120945664 \
      --el KEY_USERDATA_SIZE 8589934592

`KEY_SYSTEM_SIZE` is the size of the **unpacked** image, so it changes with every
build. Wait until the notification says the system is ready, then tap **Restart**.

## Starting Lineage again

A normal restart returns to Samsung's Android. To start Lineage once more:

    adb shell gsi_tool enable -s
    adb reboot

To remove it, start Samsung's Android and choose **Discard** in the DSU notification.

## Fix: touch stops working after the screen turns off

Without the fix, touch stops when the screen turns off and on again, even during
setup. A restart brings it back [owner].

1. Keep the screen on while plugged in: `adb shell svc power stayon true`
2. Restart into Lineage, as above, and finish the setup.
   **Leave "Update Lineage Recovery" unticked**, to keep Samsung's recovery.
3. Settings > Phh Treble Settings > Misc features > **Force allow Always-On Display**
4. Restart into Lineage again.

**Keep Settings > Display > "Always show time and info" on.** It is the Always-On
Display, so turning it off brings the problem back [owner]. If that happens:

1. Unplug the cable and hold Volume Down + Power for about 10 seconds. The phone
   restarts and touch works until the screen turns off. Nothing is erased.
2. Before the screen turns off, turn "Always show time and info" on again.

Checked: screen off for about 50 seconds with the power button, then normal touches in
the kernel log [device]. The touch chip is a Novatek (`NVT-ts`) [device]; other A12
units may have a different one. The idea comes from an
[XDA guide](https://xdaforums.com/t/how-to-fix-touchscreen-issues-on-mtk-gsi-roms-after-screen-off.4799502/)
[forum].

## First hardware check

| Part | Result |
|---|---|
| Display, touch, buttons | working [owner] |
| Wi-Fi and internet | working [device] |
| Bluetooth | turns on [device], pairing not tested |
| Cameras, fingerprint, sensors | detected [device], not tested |
| Sound | not tested |
| Calls, mobile data | not tested, no SIM |

## Limits

- Unofficial `userdebug` build with public test keys, security patch 2025-03-05.
- `ro.adb.secure=0` [device]: any computer connected by USB gets access without a
  prompt. Do not keep private data or accounts on it.
- This is not a permanent installation (G3).
