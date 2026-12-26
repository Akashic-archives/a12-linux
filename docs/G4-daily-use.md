# G4: Daily use of LineageOS 19.1

Started 2026-12-23. **[owner]** means noticed by hand, **[device]** means read over adb,
**[code]** means read from the image, **[assumption]** is not verified.

## Open problems

| Problem | Known so far |
|---|---|
| Scrolling is a bit glitchy. When changing from scrolling down to up, it first moves further down, glitches, then goes up [owner] | Janky frames: 10% in F-Droid, 19% in the launcher; the display service counted 12,932 frames missed because of the GPU [device]. No normal value to compare with. Seems to affect some apps only [owner]. Cause unknown |
| In F-Droid, a whole word can be typed with nothing happening, not even key animations. Then it all appears at once. Not every time [owner] | F-Droid stopped responding to the screen for up to 7 seconds at that time [device]. Typing is fine in other apps, so it is F-Droid [owner] |
| F-Droid freezes before the search opens, then works once the keyboard is visible [owner] | Probably the same freezes [assumption] |
| Almost white text on white buttons when installing an app from the browser [owner] | Cause unknown |

Touch stopped working after "Always show time and info" was turned off, and worked again
after a forced restart and turning it back on [owner]. That setting is part of the
[touch fix](G1-lineage-dsu.md), so leave it on.

No broken functions noticed so far [owner]. During the check the phone had 2.1 GB of
memory available and little waiting for the processor [device], so a general lack of
memory is unlikely.

## To do after a few weeks of daily use

- [ ] `su` on the phone: find a trustworthy copy of the `me.phh.superuser` app (it is no
      longer in F-Droid's main list), then flash 10. Whether the data can stay is not known.
- [ ] Record the screen while scrolling, to see whether the glitch is in the video
- [ ] F-Droid freezes: try another F-Droid client
- [ ] Swipe on the power button, see above
- [ ] Almost white button text: take a screenshot
- [ ] Touch: look for a fix that does not need the Always-On Display
- [ ] Bluetooth audio, headphone jack, GPS while moving
- [ ] Other rear cameras and maximum brightness, with Phh Treble Settings
- [ ] Newer security patches: try LineageOS 21 with DSU first
- [ ] Private signing keys. Decided: sign LineageOS 21 without Google apps ourselves.
      The image from 2026-12-20 has security patches from 2026-12-01 [code].
      [`make-signing-keys.sh`](../scripts/make-signing-keys.sh) creates the keys, tested
      with throwaway keys. See [signing.md](signing.md) for the script that signs the image
- [ ] Test `phone-profile.sh apply`, then consider defaults in the system image

## Saving apps and settings

[`phone-profile.sh`](../scripts/phone-profile.sh) keeps them in two text files that can
be edited by hand: [`apps.txt`](../profile/apps.txt) and
[`settings.txt`](../profile/settings.txt).

    scripts/phone-profile.sh save     # phone to files, only reads the phone
    scripts/phone-profile.sh diff     # show the differences, only reads the phone
    scripts/phone-profile.sh apply    # files to phone, asks first

It uses normal Android commands, so it should work on other phones too [assumption].
`save` and `diff` were tested here; `apply` was not. It does not save data inside apps,
Wi-Fi passwords, the home screen, or the [touch fix](G1-lineage-dsu.md).

Idea for later: put these apps and settings in the system image as defaults.

## Notes from the first three days (2026-12-23 to 26)

- Smooth apart from F-Droid [owner]. It ran 2 days and 18 hours without a restart [device].
- Battery: about three days (noted Dec 25). It is not known whether that was from a full
  charge, an estimate by the owner or Android's prediction [owner].
- Measured: 11 to 12% used in 11 hours with the screen almost always off and the
  Always-On fix active [device].
- Four crash reports [device]: F-Droid stopped responding once, System UI crashed once on
  the first start, and LineageParts crashed twice after a restart because a charging
  service is missing. Only the F-Droid problem was noticed in use [owner].

## Idea: swipe on the power button

Wanted: sliding a finger down the power button, which is also the fingerprint sensor,
opens the top bar [owner]. The sensor is a Goodix GW36T1 [device].

- Samsung's `libbauthserver.so` contains a "navigation mode" [code]. The library may be
  shared with other models, so this does not prove that it works on the A12.
- The phone's feature list only says `capacitive_powerkey_phone`, with no gestures, and
  no input device reports swipes to Android [device].
- Next step: find out how the navigation mode is requested, and whether the sensor
  answers. Not tried.

## Using it to reach servers

Weak points of LineageOS 19.1 [device]. The first three are improved by the
[signed LineageOS 21](signing.md), but its kernel and drivers are still from October 2024:

- Android patches from March 2025. Kernel and drivers from October 2024.
- `ro.adb.secure=0`: with USB debugging on, any computer gets access without a prompt.
- The system is signed with Android's public test keys. The certificate of
  `framework-res.apk` is the same as the published AOSP platform key [code], and Lineage
  warns about it [owner]. Anyone can sign an app with that key and get the rights of a
  system app. Install apps only from F-Droid.
- The bootloader is unlocked. Data is encrypted, but a stolen phone can be modified.

So: USB debugging and rooted debugging off, a strong screen lock, a separate SSH key only
for this phone with a passphrase, and that key removed from the servers if it is lost.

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
