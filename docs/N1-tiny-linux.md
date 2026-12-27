# N1: a tiny self-built Linux

Status: **research only**. Nothing built or flashed yet.

Samsung's `boot` and kernel stay untouched. The start program in Samsung's ramdisk should
hand over to `/system/bin/init` [code], and `system` is ours to replace. First goal: boot and
accept SSH over USB. Undo: flash the LineageOS image again.

Marks: **[device]** read over adb, **[code]** read in Samsung's boot image, kernel config or
firmware, **[owner]** tried by hand, **[assumption]** not proven.

## Screen, touch and Wi-Fi

| Part | Driver | Needed from us | Difficulty [assumption] |
|---|---|---|---|
| Touch | In the kernel | Read `/dev/input/event*` | Low |
| Screen | In the kernel, classic framebuffer | Draw into `fb0` | Medium |
| Wi-Fi | 4 modules in `vendor` | Start sequence below, then `wpa_supplicant` | High |

### Screen

- `/dev/graphics/fb0` exists [device]. The kernel has MediaTek's `mtkfb` driver and Samsung's
  panel driver `smcdsd_panel` for NT36525B and NT36675 panels [code].
- `/dev/dri/card0` is probably not the screen: the only display driver enabled there is for
  virtual machines (`DRM_VIRTIO_GPU`) [code]. So no normal Wayland desktop at first.
- There is no text console on the screen (`VT` is off) [code]. We need our own small program
  that draws text.
- To find out: pixel format, and whether each picture must be sent with `FBIOPAN_DISPLAY`.

### Touch

- Input device `sec_touchscreen` [device]. Drivers for Novatek and Ilitek chips are in the
  kernel [code]; this phone uses the Novatek one [device].
- The chip needs firmware at start. `vendor` does not contain it [device], and the kernel
  lists `tsp_novatek/nt36525_a12_*.bin` next to its other built-in firmware [code]. It is
  probably built in [assumption].
- Touch dies after the screen turns off, unless Always-On is active [owner]. Keep the screen
  on at first.

### Wi-Fi

From the phone's module list and Samsung's `vendor` start scripts [device]:

1. Load `wmt_drv.ko`. `wmt_loader` detects the chip (`/dev/wmtdetect`).
2. `wmt_launcher -p /vendor/firmware/` loads the chip's firmware (`/dev/stpwmt`).
3. Load `wmt_chrdev_wifi.ko`, then `wlan_drv_gen4m.ko`. `connfem.ko` is loaded too.
4. Turn Wi-Fi on. On other MediaTek phones: write `1` to `/dev/wmtWifi`, see the
   [postmarketOS wiki](https://wiki.postmarketos.org/wiki/WiFi). Not checked here.
5. Run `wpa_supplicant` on `wlan0`.

`wmt_loader` and `wmt_launcher` are Android programs. They need Android's C library and
properties, or a small replacement written by us.

## Plan, one step per flash

- [ ] 1. Boot, network over USB, SSH. Screen and Wi-Fi unused
- [ ] 2. Text on the screen
- [ ] 3. Touch
- [ ] 4. Wi-Fi

Before step 1, find out: how the ramdisk starts our program, what happens to SELinux without
Android's rules, whether a watchdog restarts the phone, and how to read logs if it fails.
