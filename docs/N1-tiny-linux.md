# N1: a tiny self-built Linux

Status: **step 1 built and tested in a virtual machine**. Not flashed yet.

Wish: like starting straight into a root terminal, with Wi-Fi, compiled by ourselves as far
as possible [owner].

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

## Step 1

    n1/build.sh        # compiles everything, makes tools/n1/n1.img
    n1/test-vm.sh      # starts it in a virtual machine

Compiled from source: GCC 14.3.0 and binutils 2.44 (only used on the PC), musl 1.2.6,
BusyBox 1.38.0 and Dropbear 2026.95. The finished system is about 2 MB.

- **Start**: Samsung's ramdisk is Android 12's first stage. It mounts `system`, makes it the
  root folder and runs `/system/bin/init selinux_setup` [code]. Ours is BusyBox.
- **SELinux**: we load no rules, and the kernel config has no "always enforce" option [code].
  So it should not block anything [assumption].
- **Watchdog**: Android runs `watchdogd` [device], so we run BusyBox's `watchdog` too.
- **Data**: the system runs read-only, and `/root` and `/tmp` are in memory. Before anything
  else, the internal storage is set read-only and gets no files in `/dev`. Root could undo
  that on purpose, but not by accident.
- **SSH** listens only on the USB network, and password login is not compiled in.
- **Serial port**: a second way in over USB, **without a password**. Holding the phone is
  enough, as with the unlocked bootloader. To be removed once SSH works.
- **Signs**: one buzz and blink = started, two = USB is ready, three = done.

Tested in the virtual machine: start, network address, SSH with the right key, SSH refused
with a wrong key, terminal, and writing to a fake internal storage refused. **Not** tested:
Samsung's real start program, kernel, USB controller, buzzer and screen.

### Why Samsung's 4.19 kernel

The kernel is inside `boot`, and the phone rejects a changed `boot` ([M3](M3-boot-test.md)).
`KEXEC`, the normal way to start another kernel from a running one, is off [code].
