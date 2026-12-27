#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Copyright (c) 2026 Akashic-archives
# Boot n1.img in a virtual machine that imitates the start of the phone, and test the
# USB network, SSH and the write protection. The phone is not used.
# Run n1/build.sh first. Needs in tools/n1/vm: qemu-system-aarch64 (in root/) and a
# compiled arm64 kernel 4.19 with dummy_hcd (a simulated USB port).
set -euo pipefail

here=$(cd "$(dirname "$0")" && pwd)
work=$(cd "$here/../tools/n1" && pwd)
keys=$(cd "$here/../private/n1" && pwd)
vm=$work/vm
export PATH=$PATH:/usr/sbin

# 1. A small start system (initramfs) with our imitation of Samsung's start program
ram=$vm/initramfs
rm -rf "$ram"
mkdir -p "$ram"/{bin,dev,proc,sys,system,mnt,testfiles}
cp "$work/rootfs/bin/busybox" "$ram/bin/"
cp "$here/vm/init" "$ram/init"
cp "$here/vm/test" "$keys/known_hosts" "$ram/testfiles/"
"$work/build/dropbear-host/dropbearconvert" openssh dropbear \
  "$keys/ssh_key" "$ram/testfiles/key" 2> /dev/null
printf '%s\n' '#!/bin/sh' '[ "$1" = bound ] || exit 0' \
  'ifconfig $interface $ip netmask $subnet' 'echo "address from the phone: $ip"' \
  > "$ram/testfiles/dhcp"
"$work/toolchain/bin/aarch64-linux-musl-gcc" -static -o "$ram/testfiles/moveif" \
  "$here/vm/moveif.c"
chmod 755 "$ram/init" "$ram"/testfiles/{test,dhcp}
(cd "$ram" && find . | cpio -o -H newc -R 0:0 --quiet) | gzip > "$vm/initramfs.gz"

# 2. An empty disk that stands for the phone's internal storage
rm -f "$vm/disk"
truncate -s 64M "$vm/disk"
printf 'label: gpt\nsize=16M\nsize=16M\n' | sfdisk -q "$vm/disk"
before=$(sha256sum < "$vm/disk")

# 3. Start the virtual machine; it switches itself off
libraries=$(find "$vm/root" -name '*.so*' -printf '%h\n' | sort -u | tr '\n' ':')
qemu=$(find "$vm/root" -name qemu-system-aarch64)
LD_LIBRARY_PATH=$libraries timeout 200 "$qemu" -L "$vm/root/usr/share/qemu" \
  -M virt -cpu cortex-a53 -smp 4 -m 1024 -nographic -nic none -no-reboot \
  -kernel "$vm"/linux-4.19.*/arch/arm64/boot/Image -initrd "$vm/initramfs.gz" \
  -append "console=ttyAMA0 printk.devkmsg=on panic=1" \
  -drive if=none,id=sys,format=raw,readonly=on,file="$work/n1.img" \
  -device virtio-blk-pci,drive=sys \
  -drive if=none,id=sd,format=raw,file="$vm/disk" \
  -device sdhci-pci -device sd-card,drive=sd \
  < /dev/null > "$vm/boot.log" 2>&1 || echo "the virtual machine stopped with an error"

# 4. Results
grep -a -oE 'TEST .*' "$vm/boot.log" | tr -d '\r' || echo "no test output, see $vm/boot.log"
if [ "$before" = "$(sha256sum < "$vm/disk")" ]; then
  echo "OK: internal storage unchanged"
else
  echo "FAIL: internal storage was changed"
fi
