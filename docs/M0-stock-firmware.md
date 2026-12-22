# M0: Stock firmware

Date: 2026-12-22. Nothing was written to the phone.

Every claim is marked **[device]** (verified on device), **[source]** (read from
the firmware or from Samsung's server) or **[assumption]**.

## 1. Identify the region

With USB debugging on, `adb shell getprop NAME` reads one property. Avoid
publishing a full `getprop` dump: it can contain identifiers.

| Property | Value | Meaning |
|---|---|---|
| `ro.product.model` | SM-A125F | model [device] |
| `ro.boot.hardware` | mt6765 | SoC [device] |
| `ro.csc.sales_code` | MWD | active CSC, Morocco [device] |
| `ro.omc.build.version` | A125FOJM6CXJ5 | CSC version, family OJM [device] |
| `ro.bootloader` | A125FXXS6CXJ5 | bootloader version [device] |
| `gsm.version.baseband` | A125FXXS6CXJ1 | modem version [device] |
| `ro.boot.flash.locked` | 1 | bootloader locked [device] |
| `ro.boot.verifiedbootstate` | green | verified stock boot [device] |
| `ro.boot.warranty_bit` | 0 | warranty bit not set [device] |

Your region may differ. Use your own CSC below.

## 2. Find the matching build

Tool: [samloader 3.0.0](https://github.com/topjohnwu/samloader-rs/releases/tag/3.0.0).
It can also flash phones; M0 uses only the commands shown here.

    samloader check-update -m SM-A125F -r MWD --all

Samsung lists this as the latest build for MWD, matching the phone in every
part (AP/CSC/modem/AP) [source]:

    A125FXXS6CXJ5/A125FOJM6CXJ5/A125FXXS6CXJ1/A125FXXS6CXJ5

## 3. Download it

The version is pinned so a newer build cannot be fetched by accident.

    samloader download -m SM-A125F -r MWD --no-extract -d . \
      -v A125FXXS6CXJ5/A125FOJM6CXJ5/A125FXXS6CXJ1/A125FXXS6CXJ5

Result: `SM-A125F_3_20241016135110_3x590v2147_fac.zip`, 4219589128 bytes.

## 4. Verify and hash it

    scripts/verify-firmware.sh FIRMWARE.zip path/to/samloader OUTPUT.sha256

Hashes: [firmware-MWD-A125FXXS6CXJ5.sha256](firmware-MWD-A125FXXS6CXJ5.sha256).

- ZIP CRC test: no errors.
- Samsung's MD5 footer: matches on all 5 packages, checked with samloader and
  separately with `md5sum`. A deliberately corrupted copy was rejected.
- The kernel in the stock `boot.img` is `4.19.188-25463247-abA125FXXS6CXJ5`
  [source], identical to `uname -r` on the phone [device].

MD5 and SHA-256 show that files are intact and identical. They do not prove who
made them; that rests on the download coming from Samsung's server.

## 5. What is inside [source]

| Package | Contents |
|---|---|
| BL | preloader, lk, param, up_param, vbmeta, efuse |
| AP | boot, recovery, dtbo, super, vbmeta, vbmeta_samsung, userdata, tee, scp, spmfw, sspm, tzar |
| CP | md1img (modem) |
| CSC_OJM | PIT, cache, omr, prism, optics |
| HOME_CSC_OJM | cache, prism, optics |

- `boot.img` is 33554432 bytes unpacked.
- `vbmeta.img` is in both BL and AP. This matters for M3.
- `CSC` contains a PIT and `HOME_CSC` does not. `CSC` is expected to wipe user
  data and `HOME_CSC` to keep it [assumption, not tested].
