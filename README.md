# Linux on the Samsung Galaxy A12 (SM-A125F, MT6765)

A public log of an attempt to boot Linux on this phone, including what fails.

> **AI disclosure:** this repository is written with the help of generative AI
> (Claude). [Nura](https://docs.postmarketos.org/policies-and-processes/development/ai-policy.html)
> (formerly postmarketOS) forbids AI-assisted contributions. Do not submit
> anything from here to Nura: no code, issues, comments or wiki text.
> This project is not affiliated with Nura or Samsung.

**Not for the A12 Nacho (SM-A127F, Exynos 850).** Flashing can brick a phone;
you do this at your own risk.

## Progress

| Milestone | Status |
|---|---|
| [M0: stock firmware identified, downloaded, hashed](docs/M0-stock-firmware.md) | Done 2026-12-22 |
| [M1: bootloader unlocked](docs/M1-bootloader-unlock.md) | Done 2026-12-23 |
| [M2: stock firmware restored once](docs/M2-stock-restore.md) | Done 2026-12-23 |
| [M3: modified boot image (go / no-go)](docs/M3-boot-test.md) | NO-GO 2026-12-23 |
| M4 to M8: custom kernel and Nura port | Blocked by M3 |
| [G1: LineageOS started temporarily with DSU](docs/G1-lineage-dsu.md) | **Works** 2026-12-23 |
| [G2: hardware checked on LineageOS](docs/G2-hardware-check.md) | Mostly working; Bluetooth audio and jack to test |
| [G3: LineageOS installed in `super`](docs/G3-super-install.md) | **Works** 2026-12-23 |
| [G4: used daily for a few weeks](docs/G4-daily-use.md) | Started 2026-12-23, scrolling is a bit glitchy |
| [G5: LineageOS 21 signed with our own keys](docs/signing.md) | **Works**, Bluetooth crashes, other hardware not rechecked |
| [N1: tiny self-built Linux on Samsung's kernel](docs/N1-tiny-linux.md) | Step 1 done: starts by itself, SSH over USB. Next: the screen |

The full plan and safety rules are in [CLAUDE.md](CLAUDE.md).
Flash attempts are recorded in [LOG.md](LOG.md).

Samsung's firmware is copyrighted, so it is not in this repository. Only the
hashes and the steps to download it from Samsung are.

## License

Copyright (c) 2026 Akashic-archives

[GPL-2.0-only](LICENSE), the same license as the Linux kernel. If you
distribute modified versions, you must share their source under it too.
This does not cover Samsung's firmware or the third-party tools mentioned here.
