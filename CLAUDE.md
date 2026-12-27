# Linux on a Samsung Galaxy A12 (SM-A125F/DS)

Learning project, shared publicly so that others can keep this phone out of e-waste.
Document failures as carefully as successes.
Original goal: boot Nura (formerly postmarketOS). M3 blocked the planned route, so
the current goal is LineageOS as a GSI on Samsung's own kernel.
The owner wants to understand the work, so explain each step before doing it.

## Known facts

- Model: SM-A125F/DS, Nura codename `samsung-a12`
- SoC: MediaTek Helio P35 (MT6765), arm64
- Firmware: A125FXXS6CXJ5 (bootloader revision 6)
- Stock kernel: 4.19.188
- Display: 720x1600 LCD. Storage: eMMC.
- Nura has no package for this phone. Every feature is listed as untested.
- One wiki user says their A12 refuses to boot with ANY modification. Tested in M3:
  an altered `vbmeta` boots, but any change to `boot` causes a restart loop.
- Region: MWD (Morocco), CSC family OJM
- State since M3: bootloader unlocked, Knox bit 0x1 (permanent), altered `vbmeta`
  installed. Since G3, LineageOS is in the `system` slot of `super`; the rest is stock
- KnoxGuard: with KG STATE "Prenormal" the phone refuses to start while anything
  custom is installed. This happened after a factory reset without internet.
- No SIM in the phone, so calls and mobile data cannot be tested

This is NOT the A12 Nacho (SM-A127F, `samsung-a12s`, Exynos 850).
Never use its kernels, device trees, uniLoader port or TWRP images.

## Safety rules

1. Never run a command that writes to the phone. This covers `heimdall flash`,
   `odin4`, `pmbootstrap flasher`, `fastboot`, `mtkclient`, and `dd` over adb.
   Print the command, explain it, and let the owner run it.
2. Only these partitions may be proposed for custom images:
   `vbmeta`, `dtbo`, `super`, `userdata`. `boot` and `recovery` only for a specific,
   researched experiment, because M3 showed that a changed `boot` restarts in a loop.
3. Never propose writing to the preloader, bootloader (`lk`), TEE, modem, `efs`,
   `nvram`, `nvdata`, `protect1`, `protect2` or `persist`.
   Exception: restoring complete, unmodified stock firmware for this model.
   Download mode, our way back, depends on the bootloader.
4. Never repartition and never use a different PIT file.
5. Never flash firmware with a bootloader revision below 6.
6. Never relock the bootloader while anything custom is installed.
7. Stop if Download mode shows KG State "Prenormal". Only stock images may be
   flashed in that state. After a wipe, start LineageOS, not Samsung's Android. If
   Samsung's Android is started after a wipe, connect to the internet and confirm
   `rlcState : Checking` over adb before restarting.
8. Before each flash, record the image's SHA-256, its size, the partition's size,
   and how to undo the change.
9. Never publish the private signing keys or their passphrase, and never ask for the
   passphrase. Check every self-made image with its script before proposing a flash.

## Working rules

- Do not guess offsets, addresses, partition names or config names.
  Read them from the stock boot image, the stock firmware or the kernel source.
- Mark every claim as "verified on device", "from source" or "assumption".
- Change one thing per flash.
- Prefer readable code and small commits.
- Log every flash attempt in `LOG.md`: date, image hash, command, what the
  screen showed, result.

## Contribution rule

Nura forbids contributions created fully or partly with generative AI.
Do not prepare merge requests, issues, comments or wiki text for Nura.
Keep this repository's work separate from anything the owner writes by hand.

## Milestones

Do not start a milestone until the previous one is done.

- [x] M0: Stock firmware for the phone's own region downloaded and hashed
- [x] M1: Bootloader unlocked, Download mode status photographed
- [x] M2: Stock firmware restored successfully once
- [x] M3: GO / NO-GO. Result: **NO-GO** for a modified `boot`. See `docs/M3-boot-test.md`
- [ ] M4-M8: **blocked by M3**. Do not start unless the owner changes the safety rules.
      M4 kernel build, M5 Nura initramfs, M6 Nura root filesystem, M7 display, touch
      and Wi-Fi, M8 mainline kernel

### GSI track (keeps Samsung's `boot`)

- [x] G1: **GO**. LineageOS 19.1 starts with DSU, touch fix found. See `docs/G1-lineage-dsu.md`
- [ ] G2: Hardware checked on the GSI: touch after screen lock, Wi-Fi, sound, camera,
      fingerprint, Bluetooth, charging
- [x] G3: **GO**. LineageOS 19.1 runs from `super`. See `docs/G3-super-install.md`
- [ ] G4: Used daily for a few weeks, problems documented

- [ ] G5: LineageOS 21 signed with our own keys. See `docs/signing.md`

### Own Linux track (keeps Samsung's `boot` and kernel), after G5

- [ ] N1: a tiny self-built Linux in the `system` slot of `super`, started by Samsung's
      untouched `boot`. First goal: SSH over USB. See `docs/N1-tiny-linux.md`

### G1 details

- DSU is Android's own way to try another system. It is stored in `userdata`, does
  not replace the installed Android, and a normal restart should return to it.
- Installing it writes to the phone, so the owner runs every command.
- Use an arm64 GSI. Record its source, version and SHA-256.
- Before starting: KG State must be "Checking".

### G3 details

- Do not start until G2 is acceptable. Others report restart loops on revision 3 and
  up when a GSI is flashed into `super` (not verified).
- Keep Samsung's `vendor`, `product` and `odm`, and build the image to fit `super`.

### M3 details

This tests the wiki warning before weeks of porting work are spent.
Use stock firmware's boot image with one harmless change (for example, patched
by Magisk) and handle vbmeta verification. If the phone rejects it, restore
stock, record the exact on-screen error, and research that error.
Do not continue to M4 until this passes.

### M4 details

- Source: opensource.samsung.com, search "SM-A125F", closest build to CXJ5
- Follow the toolchain and defconfig named in the source's own README
- Compare the config with the phone's `/proc/config.gz` if it is readable

### M5 details

- `pmbootstrap init` with vendor `samsung` and codename `a12` starts a new port
- Give it the stock `boot.img` so it can read the header values
- Keep the port in a private pmaports branch
