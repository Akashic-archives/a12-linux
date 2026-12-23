# M2: Restore stock firmware

Date: 2026-12-23. The owner ran every command that touched Download mode.
Hashes and sizes are in [LOG.md](../LOG.md), flash 1.

Claims are marked **[device]** (read over adb or from the phone's PIT),
**[owner]** (seen by the owner), **[source]** or **[assumption]**.

## 1. Avoid sending a partition map by accident

The PIT is the phone's partition map. The full `CSC` package contains one, and
samloader 3.0.0 sends a PIT found in a package without asking [source:
`odin/src/flash.rs`]. `HOME_CSC` has no PIT, so this guide uses it.

`HOME_CSC` also contains `download-list.txt`, which samloader uses as a list of
allowed files. As a result `userdata`, `param` and `omr` are not flashed [source].

## 2. Compare the partition maps (read-only)

In Download mode:

    samloader dump-pit --output device.pit

Compare it with the `.pit` file inside the `CSC` package. The files are not
byte-identical, because the phone's copy is padded to 16384 bytes. All 54 entries
matched [device]. If any entry differs on your phone, stop.

## 3. Flash

Use a direct cable, a charged phone and a PC that will not go to sleep. In
Download mode, from the folder with the extracted packages:

    samloader flash -b BL_*.tar.md5 -a AP_*.tar.md5 \
      -c CP_*.tar.md5 -s HOME_CSC_*.tar.md5

Use the build for your own region, never a lower bootloader revision than the
phone has. If it fails partway, leave the phone connected and in Download mode.

## 4. Result

| Check | Result | Basis |
|---|---|---|
| Android starts | yes | [device] |
| Bootloader, Android, CSC and modem versions | same as before | [device] |
| Kernel | 4.19.188-25463247-abA125FXXS6CXJ5 | [device] |
| Bootloader | still unlocked | [device] |
| Knox warranty bit | 0, unchanged | [device] |
| User data | kept | [device] |
| IMEI | same as before | [owner] |
| Fingerprint, camera, sound, touch, Wi-Fi | working | [owner] |
| Calls and mobile data | **not tested**, no SIM | |

Internet speed was about 34-35 Mbps before and after, with one slow run of
8 Mbps after [owner]. The Wi-Fi link is 65-72 Mbps on 2.4 GHz [device].

## Limits

- The same version was already installed, so this shows that flashing works and
  is safe to repeat. It does not prove recovery from a damaged system.
- `param`, `omr` and `userdata` were not restored.
