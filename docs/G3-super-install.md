# G3: LineageOS installed permanently

Date: 2026-12-23. The owner flashed the phone.
**Result: GO.** LineageOS 19.1 runs from `super` on bootloader revision 6, with
Samsung's untouched `boot`, and survives a normal restart.

Claims are **[device]**, **[owner]**, **[code]** (read from A125FXXS6CXJ5) or
**[assumption]**.

## Steps that worked

Starting point: unlocked bootloader, `vbmeta` with verification off
([M3](M3-boot-test.md)), DSU discarded, KG STATE `Checking`.

1. Build and check the image, as described below.
2. In Download mode: `samloader flash -p super super-lineage-19.1.img`
3. When the phone restarts, hold Volume Up + Power with the USB cable connected to
   reach recovery. Choose **Wipe data/factory reset**, then restart.
   **This erases the phone.** Do not start Samsung's Android between the wipe and Lineage.
4. Run `adb shell svc power stayon true` during setup, then apply the
   [touch fix](G1-lineage-dsu.md) and restart. Phh Treble Settings only appeared after
   opening "About phone" [owner].

To go back, flash the full stock firmware ([M2](M2-stock-restore.md)). After a wipe,
connect Samsung's Android to the internet before restarting it.

## Checked afterwards

| Check | Result |
|---|---|
| `/` comes from `super`, DSU status `normal` | yes [device] |
| Starts again after a normal restart | yes [owner] |
| KG STATE in the bootloader log after the wipe | `CHECKING` [device] |
| Touch after locking the screen | working [owner] |
| System UI | crashed once on the first start and recovered [device] |
| Button text when installing an app from the browser | almost white on white [owner], cause unknown |

## What sets KG STATE to "Prenormal"

After a factory reset without internet, this phone went to `Prenormal` and refused to
start with an altered `vbmeta` ([M3](M3-boot-test.md)).

- Samsung's KnoxGuard app in `system` does this. When Android finishes its first start
  after a reset, it changes `Checking`, `Completed` or an empty state to `Prenormal`
  [code].
- LineageOS does not contain that app. The bootloader still reported `CHECKING` after
  Lineage had started with fresh data under DSU [device].
- Wiping data in recovery and then starting **Lineage** kept `CHECKING` [device].
  Starting **Samsung's Android** after a wipe is what should be avoided offline.

## How the image is built

Samsung stores a signed header with a revision number in the first 4 KiB of `super`,
and the bootloader has code that reads it [code]. Common rebuilding tools probably drop
it, which would explain the forum warning "Fused 3 > Binary 0 [super]" [assumption].

[`make-gsi-super.py`](../scripts/make-gsi-super.py) therefore changes only the `system`
slot. It needs no extra tools:

    lz4 -dc super.img.lz4 | scripts/make-gsi-super.py system.img super-lineage.img
    lz4 -dc super.img.lz4 | scripts/make-gsi-super.py --check system.img super-lineage.img

`super.img.lz4` is inside the stock `AP` package. The check confirms that `system` is
exactly the GSI and that everything else is unchanged.

## Not known

- Whether keeping Samsung's header is what avoids the restart loops others report. We
  did not test an image without it.
- The header's signature may not match the changed contents. The bootloader logged
  `Don't need to check superonboot` [device] and did not refuse the image.
- Long-term stability. That is [G4](G4-daily-use.md), which also lists the visual
  glitches seen so far.
