#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
# Copyright (c) 2026 Akashic-archives
"""Replace the public Android test keys in a GSI with your own private keys.

Usage: sign-gsi.py KEYSTORE.p12 IN.img OUT.img [--adb-key adbkey.pub]
       sign-gsi.py --check OUT.img

Re-signs apps, overlays and APEX modules (including the apps inside them),
updates the list of trusted keys, and makes USB debugging ask for permission.
--adb-key builds in one computer that is already trusted.
Needs: java, openssl, e2fsprogs, and the tools in tools/android-signing.
"""
import argparse
import getpass
import io
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parent / "tools/android-signing"
AVBTOOL = TOOLS / "avbtool.py"
BLOCK = 4096

# SHA-256 of the certificates in AOSP build/target/product/security. Their
# private keys are published there, so anyone can sign with them.
PUBLIC = {
    "a40da80a59d170caa950cf15c18c454d47a39b26989d8b640ecd745ba71bf5dc":
        "releasekey",
    "c8a2e9bccf597c2fb6dc66bee293fc13f2fc47ec77bc6b2b0d52c11f51192ab8":
        "platform",
    "28bbfe4a7b97e74681dc55c2fbb6ccb8d6c74963733f6af6ae74d8c3a6e879fd":
        "shared",
    "465983f7791f2abeb43ea2cbdc7f21a8260b72bc08a55c839fc1a43bc741a81e":
        "media",
    "e1dbadce60dc080d15b58a014b0dcf9400e24de23fa00b287a5a982bfebda2ee":
        "networkstack",
    "a6ccc500ff0e7421200eb66a7fe174ef1b00e52ca91727070cbedf061ff76c35":
        "bluetooth",
    "abf21f9e2af1d881cc673fddcefa6ed9c269a437bd64b279cf45844cfd589126":
        "sdk_sandbox",
    "fae9122a8721d6e2a196d2224dffcf773c9127e2bb956cbddb40b009192ffdfd":
        "nfc",
}


def run(*cmd, **kw):
    done = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, **kw)
    if done.returncode:
        sys.exit(f"error: {cmd[0]} failed\n{done.stdout[-1500:]}{done.stderr[-1500:]}")
    return done.stdout


def java(mode, jobs, *args):
    root = TOOLS / "root/usr/share/java"
    jars = ":".join(str(root / n) for n in ("apksig.jar", "apksigner.jar"))
    return run("java", "-cp", jars, HERE / "ApkKeys.java", mode, *args,
               input="".join(j + "\n" for j in jobs))


def debugfs(image, commands, write=False):
    """Run debugfs commands and stop on any message that is not a prompt."""
    cmd = ["debugfs"] + (["-w"] if write else []) + ["-f", "/dev/stdin", str(image)]
    done = subprocess.run(cmd, input="\n".join(commands) + "\n",
                          capture_output=True, text=True)
    errors = [l for l in done.stderr.splitlines() if not l.startswith("debugfs 1.")]
    if done.returncode or errors:
        sys.exit("error: debugfs: " + "\n".join(errors[:5]))
    return done.stdout


def fsck(image, *extra):
    done = subprocess.run(["e2fsck", "-f", "-y", *extra, str(image)],
                          capture_output=True, text=True)
    if done.returncode > 1:
        sys.exit(f"error: e2fsck: {done.stdout[-1500:]}")


def list_files(image):
    """Return {path: (mode, uid, gid)} for all regular files."""
    files, folders = {}, ["/"]
    while folders:
        found, folder = [], None
        for line in debugfs(image, [f'ls -p "{d}"' for d in folders]).splitlines():
            if line.startswith("debugfs: ls -p"):
                folder = line.split('"')[1].rstrip("/")
                continue
            part = line.split("/")
            if len(part) < 7 or part[5] in ("", ".", "..", "lost+found"):
                continue
            path = f"{folder}/{part[5]}"
            if part[2].startswith("04"):
                found.append(path)
            elif part[2].startswith("10"):
                files[path] = (part[2], part[3], part[4])
        folders = found
    return files


def extract(image, paths, folder):
    folder.mkdir()
    local = {p: folder / f"{i}{Path(p).suffix}" for i, p in enumerate(paths)}
    debugfs(image, [f'dump "{p}" "{f}"' for p, f in local.items()])
    return local


def make_room(image, extra_bytes):
    """Grow the file system and give every file its own blocks."""
    info = run("dumpe2fs", "-h", image)
    blocks = int(re.search(r"^Block count:\s+(\d+)", info, re.M)[1])
    os.truncate(image, blocks * BLOCK)          # drop the old AVB footer
    if "shared_blocks" in info:
        extra_bytes += blocks * BLOCK // 2
    run("resize2fs", "-f", image, blocks + extra_bytes // BLOCK + 512)
    if "shared_blocks" in info:
        fsck(image, "-E", "unshare_blocks")


def replace(image, changes, files, work):
    """Replace file contents; keep mode, owner and SELinux label."""
    work.mkdir()
    label = {p: work / f"{i}.label" for i, p in enumerate(changes)}
    debugfs(image, [f'ea_get -f "{label[p]}" "{p}" security.selinux'
                    for p in changes if p in files])
    commands = []
    for path, local in changes.items():
        mode, uid, gid = files.get(path, ("100644", "0", "0"))
        if path in files:
            commands.append(f'rm "{path}"')
        commands += [f'cd "{os.path.dirname(path)}"',
                     f'write "{local}" "{os.path.basename(path)}"', "cd /",
                     f'sif "{path}" mode 0{mode}', f'sif "{path}" uid {uid}',
                     f'sif "{path}" gid {gid}']
        if label[path].exists():
            commands.append(f'ea_set -f "{label[path]}" "{path}" security.selinux')
    debugfs(image, commands, write=True)


def certificates(local):
    """Return {path: (hash, owner)} for the given {path: local file}."""
    back = {str(f): p for p, f in local.items()}
    result = {}
    for line in java("certs", back).splitlines():
        digest, name, owner = line.split("\t")
        result[back[name]] = (digest, owner)
    return result


def own_key(digest, owner):
    """Name of the private key that replaces this certificate, or None."""
    name = PUBLIC.get(digest)
    # Module certificates such as CN=com.android.wifi are published as well.
    return name or ("releasekey" if "O=Android," in owner else None)


def open_apex(path):
    apex = zipfile.ZipFile(path)
    if "original_apex" in apex.namelist():      # compressed module (.capex)
        apex = zipfile.ZipFile(io.BytesIO(apex.read("original_apex")))
    return apex


def payload_info(payload):
    text = run(sys.executable, "-I", AVBTOOL, "info_image", "--image", payload)
    return (re.search(r"Original image size:\s+(\d+)", text)[1],
            re.search(r"Salt:\s+([0-9a-f]+)", text)[1],
            re.search(r"Prop: apex\.key -> '([^']+)'", text)[1])


class Signer:
    def __init__(self, keystore, work):
        self.keystore, self.work = keystore, work
        self.pem = work / "releasekey.pem"
        self.pubkey = work / "releasekey.avbpubkey"
        self.pem.touch(0o600)
        text = run("openssl", "pkcs12", "-in", keystore, "-nocerts", "-nodes",
                   "-passin", "env:KEYPASS")
        blocks = re.findall(r"friendlyName: (\S+).*?(-----BEGIN PRIVATE KEY-----.*?"
                            r"-----END PRIVATE KEY-----)", text, re.S)
        self.pem.write_text(dict(blocks)["releasekey"] + "\n")
        run(sys.executable, "-I", AVBTOOL, "extract_public_key",
            "--key", self.pem, "--output", self.pubkey)

    def certificate(self, alias):
        return run("keytool", "-exportcert", "-rfc", "-keystore", self.keystore,
                   "-storepass:env", "KEYPASS", "-alias", alias)

    def apks(self, local, note):
        """Sign apps that use public keys; return {path: signed file}."""
        jobs, signed = [], {}
        for path, (digest, owner) in certificates(local).items():
            key = own_key(digest, owner)
            if key is None:
                print(f"  left as it is, not a public key: {note}{path} ({owner})")
                continue
            signed[path] = Path(f"{local[path]}.signed")
            jobs.append(f"{local[path]}\t{signed[path]}\t{key}")
        if jobs:
            java("sign", jobs, self.keystore)
        return signed

    def apex(self, item):
        """Rebuild one module with our key; return an unsigned container."""
        path, local = item
        work = Path(f"{local}.d")
        work.mkdir()
        payload, out = work / "apex_payload.img", work / "new.apex"
        apex = open_apex(local)
        payload.write_bytes(apex.read("apex_payload.img"))
        size, salt, name = payload_info(payload)
        files = list_files(payload)
        inner = [p for p in files if p.endswith(".apk")]
        if inner:
            signed = self.apks(extract(payload, inner, work / "apk"), f"{name}:")
            grow = sum(f.stat().st_size for f in signed.values())
            make_room(payload, grow + (4 << 20))
            replace(payload, signed, files, work / "labels")
            fsck(payload)
            run("resize2fs", "-M", payload)
        else:
            os.truncate(payload, int(size))
        run(sys.executable, "-I", AVBTOOL, "add_hashtree_footer", "--image", payload,
            "--do_not_generate_fec", "--algorithm", "SHA256_RSA4096",
            "--hash_algorithm", "sha256", "--partition_name", "", "--salt", salt,
            "--prop", f"apex.key:{name}", "--key", self.pem)
        plain = work / "plain.zip"
        with zipfile.ZipFile(plain, "w") as new:
            for entry in apex.infolist():
                if entry.filename.startswith("META-INF/"):
                    continue
                data = {"apex_payload.img": payload, "apex_pubkey": self.pubkey}.get(entry.filename)
                info = zipfile.ZipInfo(entry.filename, (2009, 1, 1, 0, 0, 0))
                info.compress_type = entry.compress_type
                new.writestr(info, data.read_bytes() if data else apex.read(entry))
        payload.unlink()
        zipalign(plain, out)
        plain.unlink()
        return path, out


def zipalign(source, target):
    tool = TOOLS / "root/usr/lib/android-sdk/build-tools/debian/zipalign"
    libs = {str(p.parent) for p in (TOOLS / "root").rglob("*.so*")}
    run(tool, "-f", str(BLOCK), source, target,
        env={**os.environ, "LD_LIBRARY_PATH": ":".join(sorted(libs))})


def der_hex(pem):
    import base64
    return base64.b64decode("".join(pem.split("-----")[2].split())).hex()


def text_changes(image, files, signer, work, adb_key):
    """Trusted key lists, update certificate and build properties."""
    names = [p for p in files if p.endswith("_mac_permissions.xml")
             or p.endswith("/otacerts.zip") or p.endswith("/build.prop")]
    changes = {}
    ours = {n: der_hex(signer.certificate(n)) for n in
            ("platform", "media", "networkstack", "bluetooth", "sdk_sandbox", "releasekey")}
    seinfo = {"platform": "platform", "media": "media", "network_stack": "networkstack",
              "bluetooth": "bluetooth", "sdk_sandbox": "sdk_sandbox"}
    for path, local in extract(image, names, work).items():
        if path.endswith(".zip"):
            with zipfile.ZipFile(local, "w") as certs:
                certs.writestr("releasekey.x509.pem", signer.certificate("releasekey"))
        elif path.endswith(".xml"):
            def swap(match):
                key = seinfo.get(match[2])
                if key is None:
                    print(f"  signer kept in {path}: {match[2]}")
                    return match[0]
                return f'<signer signature="{ours[key]}"><seinfo value="{match[2]}"/>'
            text = re.sub(r'<signer signature="([0-9a-f]+)"><seinfo value="([^"]+)"/>',
                          swap, local.read_text())
            local.write_text(text)
        else:
            text = local.read_text().replace("test-keys", "release-keys")
            local.write_text(text.replace("ro.adb.secure=0", "ro.adb.secure=1"))
        changes[path] = local
    if adb_key:
        # Keep only the key itself; the comment holds a user and computer name.
        (work / "adb_keys").write_text(adb_key.read_text().split()[0] + " a12-owner\n")
        changes["/adb_keys"] = work / "adb_keys"
    return changes


def sign(args):
    os.environ["KEYPASS"] = getpass.getpass("Passphrase of your keys: ")
    os.umask(0o077)
    with tempfile.TemporaryDirectory(dir=args.output.parent, prefix="signing-") as tmp:
        work = Path(tmp)
        signer = Signer(args.keystore, work)
        image = work / "system.img"
        shutil.copyfile(args.input, image)
        files = list_files(image)
        apps = [p for p in files if p.endswith(".apk")]
        modules = [p for p in files if p.endswith((".apex", ".capex"))]
        print(f"signing {len(apps)} apps")
        changes = signer.apks(extract(image, apps, work / "apps"), "")
        print(f"rebuilding {len(modules)} modules")
        local = extract(image, modules, work / "modules")
        with ThreadPoolExecutor(4) as pool:
            built = dict(pool.map(signer.apex, local.items()))
        java("sign", [f"{f}\t{f}.signed\treleasekey" for f in built.values()], signer.keystore)
        removed = []
        for path, new in built.items():
            target = re.sub(r"\.capex$", ".apex", path)
            if target != path:
                removed.append(path)
                files[target] = files[path]
            changes[target] = Path(f"{new}.signed")
        changes.update(text_changes(image, files, signer, work / "text", args.adb_key))
        print("writing the image")
        make_room(image, sum(f.stat().st_size for f in changes.values()) // 2)
        # A renamed module does not exist yet: give it its old label.
        label = work / "module.label"
        fresh = {p for p in changes if p not in list_files(image)}
        existing = {p: m for p, m in files.items() if p not in fresh}
        if removed:
            debugfs(image, [f'ea_get -f "{label}" "{removed[0]}" security.selinux'])
            debugfs(image, [f'rm "{p}"' for p in removed], write=True)
        replace(image, changes, existing, work / "labels")
        commands = []
        for path in fresh - {"/adb_keys"}:
            commands.append(f'ea_set -f "{label}" "{path}" security.selinux')
        if "/adb_keys" in fresh:
            (work / "adb.label").write_bytes(b"u:object_r:adb_keys_file:s0\0")
            commands.append(f'ea_set -f "{work}/adb.label" /adb_keys security.selinux')
        debugfs(image, commands, write=True)
        fsck(image)
        run("resize2fs", "-M", image)
        os.replace(image, args.output)
    print(f"done: {args.output}, {args.output.stat().st_size} bytes")


def check(image):
    bad = []
    with tempfile.TemporaryDirectory(dir=image.parent, prefix="check-") as tmp:
        work = Path(tmp)
        files = list_files(image)
        apps = extract(image, [p for p in files if p.endswith(".apk")], work / "apps")
        modules = extract(image, [p for p in files if p.endswith((".apex", ".capex"))],
                          work / "modules")
        found = certificates({**apps, **modules})
        for path, local in modules.items():
            with zipfile.ZipFile(local) as apex:
                entry = apex.getinfo("apex_payload.img")
                with open(local, "rb") as raw:
                    raw.seek(entry.header_offset + 26)
                    sizes = raw.read(4)
                start = (entry.header_offset + 30 + int.from_bytes(sizes[:2], "little")
                         + int.from_bytes(sizes[2:], "little"))
                if entry.compress_type or start % BLOCK:
                    bad.append(f"payload not aligned: {path}")
                payload = Path(f"{local}.img")
                payload.write_bytes(apex.read(entry))
                pubkey = Path(f"{local}.key")
                pubkey.write_bytes(apex.read("apex_pubkey"))
            run(sys.executable, "-I", AVBTOOL, "verify_image", "--image", payload)
            text = run(sys.executable, "-I", AVBTOOL, "info_image", "--image", payload)
            digest = run("sha1sum", pubkey).split()[0]
            if f"Public key (sha1):        {digest}" not in text:
                bad.append(f"key in module does not match: {path}")
            inner = [p for p in list_files(payload) if p.endswith(".apk")]
            if inner:
                inside = extract(payload, inner, Path(f"{local}.apk"))
                found.update({f"{path}:{p}": c for p, c in certificates(inside).items()})
            payload.unlink()
        texts = extract(image, [p for p in files if p.endswith("/build.prop")], work / "text")
        for path, local in texts.items():
            for word in ("test-keys", "ro.adb.secure=0"):
                if word in local.read_text():
                    bad.append(f"{word} in {path}")
        labels = debugfs(image, [f'ea_get "{p}" security.selinux' for p in files])
        if labels.count("u:object_r:") != len(files):
            bad.append("a file has no SELinux label")
    bad += [f"public key: {p}" for p, (d, o) in found.items() if own_key(d, o)]
    count = {}
    for digest, owner in found.values():
        count[owner] = count.get(owner, 0) + 1
    for owner, number in sorted(count.items(), key=lambda x: -x[1]):
        print(f"{number:5} {owner}")
    print("\n".join(["PROBLEMS:"] + bad[:40]) if bad else
          f"OK: {len(found)} signatures valid, none with a known public key")
    return 1 if bad else 0


def main():
    os.environ["PATH"] += ":/usr/sbin:/sbin"
    if sys.argv[1:2] == ["--check"] and len(sys.argv) == 3:
        return check(Path(sys.argv[2]).resolve())
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("keystore", type=Path)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--adb-key", type=Path)
    args = parser.parse_args()
    args.output = args.output.resolve()
    if args.output.exists():
        sys.exit("error: the output file already exists")
    sign(args)
    return 0


if __name__ == "__main__":
    sys.exit(main())
