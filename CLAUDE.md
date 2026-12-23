# Linux on a Samsung Galaxy A12 (SM-A125F/DS)

Private learning project. Goal: boot Nura (formerly postmarketOS) on this phone.
The owner wants to understand the work, so explain each step before doing it.

## Known facts

- Model: SM-A125F/DS, Nura codename `samsung-a12`
- SoC: MediaTek Helio P35 (MT6765), arm64
- Firmware: A125FXXS6CXJ5 (bootloader revision 6)
- Stock kernel: 4.19.188
- Display: 720x1600 LCD. Storage: eMMC.
- Nura has no package for this phone. Every feature is listed as untested.
- One wiki user says their A12 refuses to boot with ANY modification.

This is NOT the A12 Nacho (SM-A127F, `samsung-a12s`, Exynos 850).
Never use its kernels, device trees, uniLoader port or TWRP images.

## Safety rules

1. Never run a command that writes to the phone. This covers `heimdall flash`,
   `odin4`, `pmbootstrap flasher`, `fastboot`, `mtkclient`, and `dd` over adb.
   Print the command, explain it, and let the owner run it.
2. Only these partitions may be proposed for custom images:
   `boot`, `recovery`, `vbmeta`, `dtbo`, `super`, `userdata`.
3. Never propose writing to the preloader, bootloader (`lk`), TEE, modem, `efs`,
   `nvram`, `nvdata`, `protect1`, `protect2` or `persist`.
   Exception: restoring complete, unmodified stock firmware for this model.
4. Never repartition and never use a different PIT file.
5. Never flash firmware with a bootloader revision below 6.
6. Never relock the bootloader while anything custom is installed.
7. Stop if Download mode shows KG State "Prenormal".
8. Before each flash, record the image's SHA-256, its size, the partition's size,
   and how to undo the change.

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
- [x] M3: NO-GO for a custom kernel (altered vbmeta boots; any boot change loops). See docs/M3-boot-test.md
- [ ] M4: Samsung's kernel source builds, and stock Android boots with it
- [ ] M5: Nura initramfs starts, debug shell reachable over USB
- [ ] M6: Nura root filesystem boots, SSH over USB works
- [ ] M7: Display, touch, Wi-Fi
- [ ] M8: Try the MT6765 mainline kernel fork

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
