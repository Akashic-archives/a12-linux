# Signing a GSI with your own keys

Public GSIs without Google apps are signed with Android's test keys. Their private keys
are published, so anyone can make an app that the system trusts like its own.
[`sign-gsi.py`](../scripts/sign-gsi.py) replaces them.

Status: **works on the phone**. LineageOS 21 signed this way starts, both with the old 19.1
data and after a wipe [device]. See flash 11 in [LOG.md](../LOG.md).

## Tools (Debian, no root needed)

Java, OpenSSL and e2fsprogs must be installed. From the repository's folder:

    mkdir -p tools/android-signing/{debs,root} && cd tools/android-signing/debs
    apt-get download apksigner libapksig-java zipalign android-libbacktrace \
      android-libbase android-libcutils android-liblog android-libutils \
      android-libziparchive libzopfli1
    for d in *.deb; do dpkg-deb -x "$d" ../root; done
    curl -fsSL 'https://android.googlesource.com/platform/external/avb/+/refs/heads/main/avbtool.py?format=TEXT' \
      | base64 -d > ../avbtool.py

## Use

    scripts/make-signing-keys.sh
    scripts/sign-gsi.py private/keys/a12-signing.p12 system.img system-signed.img \
      --adb-key ~/.android/adbkey.pub
    scripts/sign-gsi.py --check system-signed.img

Then build the `super` image with [`make-gsi-super.py`](../scripts/make-gsi-super.py).
Moving from differently signed builds needs a data wipe.

## What it changes

- 660 apps and overlays, and 39 APEX modules including the apps inside them. Many apps are
  in the image twice, because it also has an unpacked copy of the modules.
- `plat_mac_permissions.xml`, which says which keys get special system rights
- The certificate for system updates, and `test-keys` in the build properties
- `ro.adb.secure=1`: USB debugging asks for permission. `--adb-key` builds in the public
  key of one computer, so that problems can still be examined if the system does not start.

All other files are identical to the original, checked file by file.

## Limits

- This protects against apps signed with the public keys. It does not lock the bootloader:
  someone holding the phone can still replace the system.
- `HalfSheetUX.apk` and the `mediashell` entry use other Google certificates and were left
  as they are. Whether those keys are public is not known.
- All modules use one key. Android's own builds use one key per module.

## LineageOS 21 on this phone

- **Touch**: same [fix](G1-lineage-dsu.md) as on 19.1. "Always show time and info" was not
  in the Display settings until the phone was restarted after turning on "Force allow
  Always-On Display" [owner]. Android reads that change only when it starts [device].
- **Bluetooth crashes** each time it starts [device]. Android asks the chip for a setting
  (`READ_DEFAULT_ERRONEOUS_DATA_REPORTING`), the chip answers "unknown command", and
  Android 14 stops on that answer. The signing is probably not the cause [assumption].
  To try: Phh Treble Settings > Misc features > the Bluetooth workaround > Mediatek. The
  app has this choice [code], but the exact menu name and the effect are not checked.
- **F-Droid** crashed once while installing apps [owner]. Android kept no crash report
  [device], so the cause is unknown. All 8 apps were installed in the end [device].
- **Button order**: `phone-profile.sh` did not save it before 2026-12-26. It now also saves
  the touch fix settings and a few from LineageOS's own settings store.
- Not tested again on 21: cameras, sound, fingerprint, GPS and battery life.
