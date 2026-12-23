# G3: LineageOS installed permanently (in progress)

Status: image built and checked on the PC, **not flashed yet**.
Claims are **[device]**, **[code]** (read from A125FXXS6CXJ5) or **[assumption]**.

## What sets KG STATE to "Prenormal"

After a factory reset without internet, this phone went to `Prenormal` and refused to
start with an altered `vbmeta` ([M3](M3-boot-test.md)).

- Samsung's KnoxGuard app in `system` does this. When Android finishes its first start
  after a reset, it changes `Checking`, `Completed` or an empty state to `Prenormal`
  [code].
- LineageOS does not contain that app. The bootloader still reported `CHECKING` after
  Lineage had started with fresh data under DSU [device].
- So wiping data and then starting **Lineage** should keep `Checking`, while starting
  **Samsung's Android** after a wipe should not [assumption]. We found no sign that
  the recovery changes the state, but did not prove it.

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

## Not known yet

- The header's signature may no longer match the changed contents. On normal starts the
  bootloader logged `Don't need to check superonboot` [device], but it might check
  after `super` has been flashed.
- Whether this avoids the restart loops others report.
