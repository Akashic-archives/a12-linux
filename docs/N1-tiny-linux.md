# N1: a tiny self-built Linux

Status: **step 1 done** (flash 13): it starts by itself and SSH over USB works. Step 2, a
terminal on the screen, works when started by hand. Its image is not flashed yet.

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
- Visible 720 × 1600, memory for three pictures. Each line is 736 pixels (2944 bytes) long.
  32 bits per pixel, in the byte order red, green, blue, alpha [device].
- `FBIOPAN_DISPLAY` is accepted [device]. We call it after every change. Not tested: whether
  the screen also updates without it.
- The test picture of `n1/src/fbtest.c` was right: colors, order, not slanted. The round
  corners and the camera notch hide some pixels [owner].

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

- [x] 1. Boot, network over USB, SSH. Screen and Wi-Fi unused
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
  enough, as with the unlocked bootloader. It made the repair below possible. To be removed
  once the system is reliable.
- **Signs**: one buzz and blink = started, two more = USB is ready, three more = done. So 6
  in total means that the whole start script ran.

Tested in the virtual machine: start, network address, SSH with the right key, SSH refused
with a wrong key, terminal, 3 MB transfer, and writing to a fake internal storage refused.

### Result on the phone

Samsung's start program accepts our system, and the start script runs to the end. Storage is
read-only (all 52 `mmcblk0*` entries), buzzer, backlight and serial port work, and the phone
stayed up for more than 1.5 hours [device]. About 100 MB of 3747 MB memory is used.

SSH did not work at first, because of two problems in Samsung's USB network driver. The
virtual machine has neither, since it uses the standard driver.

1. **NCM holds packets back.** The phone only sent when 31 packets were waiting: 10 pings gave
   nothing, 200 gave exactly 6 × 31 [device]. The standard driver sends a part-filled bundle
   after a short time (`TX_TIMEOUT_NSECS` in `f_ncm.c`). That does not seem to happen here.
   Fix: use **RNDIS** instead of NCM.
2. **Damaged packets.** The driver says it can send a packet in pieces (`sg` on), but data
   packets then arrive with a wrong checksum: exactly 10 in every SSH attempt. RNDIS alone did
   not make SSH work. Fix: turn `sg` off, with our small program `n1/src/offload.c`. After
   that: no wrong checksums [device].

With both fixes, ping takes about 1 ms, and 50 MB took 2 s from the phone and 4 s to the
phone [device]. The reasons inside the driver are not proven, only what we measured.

## Step 2

`n1/src/fbshell.c` is our own small terminal. It starts a shell, understands the usual control
codes of the Linux console (`TERM=linux`) and draws the text into `/dev/fb0`: 58 columns and
61 rows. The top 88 pixels stay empty for the notch and the corners.

- Letters: [Terminus](https://terminus-font.sourceforge.net) 4.49.1 (SIL Open Font License),
  converted from its source by `n1/src/font.py`. Other sizes: `FONT=ter-u32n n1/build.sh`,
  up to 16 pixels wide.
- Typing, until touch works: run `fbshell type` in an SSH session. Ctrl-] ends it.
- Picture of the screen on the PC: see `n1/screenshot.py`.

Tested on the phone, started from memory [device]: colors, accents, box drawing, `vi`, `top`,
200000 lines in 3.8 s, 300 KB of random data, and leaving the shell. Characters that take two
columns (Chinese, emoji) are not supported.

### Why Samsung's 4.19 kernel

The kernel is inside `boot`, and the phone rejects a changed `boot` ([M3](M3-boot-test.md)).
`KEXEC`, the normal way to start another kernel from a running one, is off [code].

### Idea for later: a newer kernel through a kexec module

`kexec` might be added as a kernel module. Nobody is known to have done it on this phone.

- For it: modules are allowed and need no signature (`MODULE_SIG` is off) [device].
- To solve: modules must match Samsung's kernel exactly (`MODVERSIONS` is on) [device], so
  Samsung's kernel source is needed.
- To solve: the module needs functions that the kernel does not offer to modules
  [assumption], and all processor cores but one must be stopped cleanly.
- To solve: a new kernel needs a description of this phone's hardware (device tree) and
  drivers. Its own screen, touch and Wi-Fi support is a separate, long job.
- Starting point: [crosbreaker/kexec](https://github.com/crosbreaker/kexec), experimental.
  Its arm64 part is not verified by its author.
- Risk: it runs in memory, so a failed try should end in a normal restart [assumption].
  Internal storage must be read-only first. A new kernel must not get storage drivers at the
  start.
