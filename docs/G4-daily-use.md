# G4: Daily use of LineageOS 19.1

Started 2026-12-23. **[owner]** means noticed by hand, **[device]** means read over adb,
**[code]** means read from the image, **[assumption]** is not verified.

## Open problems

| Problem | Known so far |
|---|---|
| Scrolling is a bit glitchy. When changing from scrolling down to up, it first moves further down, glitches, then goes up [owner] | Janky frames: 10% in F-Droid, 19% in the launcher; the display service counted 12,932 frames missed because of the GPU [device]. No normal value to compare with. Cause unknown |
| Almost white text on white buttons when installing an app from the browser [owner] | Cause unknown |

No broken functions noticed so far [owner].

## Root

Magisk changes `boot`, which this phone rejects ([M3](M3-boot-test.md)). Two ways remain:

1. **From the PC, nothing to flash.** The installed image is a `userdebug` build [code].
   Turn on "Rooted debugging" in Developer options, then run `adb root` and `adb shell`.
   Not tried yet.
2. **On the phone.** The `bvS` image of the same version adds `phh-su`, its background
   service and `/system/xbin/su`. Apart from version text, we found no other difference
   in the folders we compared [code]. Apps ask through the separate app
   `me.phh.superuser`, which the image does not contain [code].
   Image built and checked, not flashed. See flash 10 in [LOG.md](../LOG.md).

**With root, any command can destroy partitions that cannot be restored from the stock
firmware**, such as `efs` and `nvram` (IMEI and calibration). Never write to them.
