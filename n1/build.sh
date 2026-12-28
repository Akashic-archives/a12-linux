#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Copyright (c) 2026 Akashic-archives
# Compile the tiny Linux for the A12 from source and make n1.img (ext4).
# Needs the usual build tools, curl and fakeroot. No root rights needed.
#   n1/build.sh          JOBS=4 n1/build.sh uses fewer processor threads
set -euo pipefail
umask 022

here=$(cd "$(dirname "$0")" && pwd)
work=$here/../tools/n1
keys=$here/../private/n1
jobs=${JOBS:-10}
target=aarch64-linux-musl
mkdir -p "$work/src" "$work/build" "$keys"
work=$(cd "$work" && pwd); keys=$(cd "$keys" && pwd); chmod 700 "$keys"
export PATH=$work/toolchain/bin:$PATH:/usr/sbin

CROSS_MAKE=33ed1915d66485ac9a5efd5995410bca6cd8ff26
BUSYBOX=busybox-1.38.0
BUSYBOX_SHA=34f9ea6ff8636f2c9241153b9114eefa9e65674a45318ae1ef95bb5f31c53bb2
DROPBEAR=dropbear-2026.95
DROPBEAR_SHA=931b8ed5e8f5493951af656bf0e52164e7cc49a073f8942fabb580472680ad36
TERMINUS=terminus-font-4.49.1
TERMINUS_SHA=d961c1b781627bf417f9b340693d64fc219e0113ad3a3af1a3424c7aa373ef79
FONT=${FONT:-ter-u24n}      # letters on the screen: 24 pixels high, n = normal, b = bold

fetch() {   # fetch URL SHA256, then unpack into build/
  local file=$work/src/${1##*/}
  [ -f "$file" ] || curl -fsSL -o "$file" "$1"
  echo "$2  $file" | sha256sum -c --quiet
  tar -C "$work/build" -xf "$file"
}

if [ ! -x "$work/toolchain/bin/$target-gcc" ]; then
  echo "== compiler and C library (GCC, musl): this is the long part"
  [ -d "$work/musl-cross-make" ] ||
    git clone -q https://github.com/richfelker/musl-cross-make "$work/musl-cross-make"
  git -C "$work/musl-cross-make" checkout -q $CROSS_MAKE
  cat > "$work/musl-cross-make/config.mak" <<EOF
TARGET = $target
OUTPUT = $work/toolchain
GCC_VER = 14.3.0
COMMON_CONFIG += --disable-nls CFLAGS="-g0 -O2" CXXFLAGS="-g0 -O2" LDFLAGS="-s"
GCC_CONFIG += --enable-languages=c,c++ --disable-libquadmath --disable-decimal-float --enable-default-pie
EOF
  nice make -C "$work/musl-cross-make" -j"$jobs" install > "$work/toolchain.log" 2>&1
fi

if [ ! -x "$work/build/$BUSYBOX/busybox" ]; then
  echo "== BusyBox"
  fetch https://busybox.net/downloads/$BUSYBOX.tar.bz2 $BUSYBOX_SHA
  cd "$work/build/$BUSYBOX"
  make defconfig > /dev/null
  sed -i -e 's/^# CONFIG_STATIC is not set/CONFIG_STATIC=y/' \
    -e "s/^CONFIG_CROSS_COMPILER_PREFIX=.*/CONFIG_CROSS_COMPILER_PREFIX=\"$target-\"/" .config
  (yes '' || true) | make oldconfig > /dev/null
  nice make -j"$jobs" > "$work/busybox.log" 2>&1
fi

for kind in host phone; do    # host: only the key tools, for use on this computer
  dir=$work/build/dropbear-$kind
  [ -d "$dir/done" ] && continue
  echo "== Dropbear ($kind)"
  fetch https://matt.ucc.asn.au/dropbear/releases/$DROPBEAR.tar.bz2 $DROPBEAR_SHA
  rm -rf "$dir"; mv "$work/build/$DROPBEAR" "$dir"; cd "$dir"
  # Keys only: remove password login from the program itself.
  echo '#define DROPBEAR_SVR_PASSWORD_AUTH 0' > localoptions.h
  if [ $kind = host ]; then
    ./configure --disable-zlib > /dev/null 2>&1
    make -j"$jobs" PROGRAMS="dropbearkey dropbearconvert" > build.log 2>&1
  else
    ./configure --host=$target --disable-zlib --enable-static > /dev/null 2>&1
    nice make -j"$jobs" MULTI=1 PROGRAMS="dropbear dbclient dropbearkey scp" > build.log 2>&1
    $target-strip dropbearmulti
  fi
  mkdir done
done

[ -d "$work/build/$TERMINUS" ] ||
  fetch https://downloads.sourceforge.net/project/terminus-font/terminus-font-4.49/$TERMINUS.tar.gz \
    $TERMINUS_SHA
python3 -I "$here/src/font.py" "$work/build/$TERMINUS/$FONT.bdf" > "$work/build/font.h"

echo "== keys (stay in private/n1, never published)"
[ -f "$keys/ssh_key" ] || ssh-keygen -q -t ed25519 -N '' -C a12 -f "$keys/ssh_key"
[ -f "$keys/host_key" ] ||
  "$work/build/dropbear-host/dropbearkey" -t ed25519 -f "$keys/host_key" > /dev/null
"$work/build/dropbear-host/dropbearkey" -y -f "$keys/host_key" |
  awk '/^ssh-ed25519/ {print "172.16.42.1", $1, $2}' > "$keys/known_hosts"

echo "== image"
root=$work/rootfs
rm -rf "$root" "$work/n1.img"; mkdir "$root"
make -s -C "$work/build/$BUSYBOX" CONFIG_PREFIX="$root" install > /dev/null
rm -f "$root/linuxrc"
cp -a "$here/rootfs/." "$root/"
chmod -R go-w "$root"       # Dropbear refuses keys if others can write to /root
chmod 755 "$root/etc/rc"
# Folders that Samsung's boot image mounts things on, and our own.
mkdir -p "$root"/{dev,proc,sys,mnt,metadata,vendor,product,odm,prism,optics,data,cache} \
  "$root"/{debug_ramdisk,second_stage_resources,apex,config,run,tmp,root} \
  "$root"/{system/bin,system/etc,usr/sbin,usr/bin,etc/dropbear,etc/skel/.ssh}
ln -s /bin/busybox "$root/system/bin/init"      # started by Samsung's boot image
cp "$work/build/dropbear-phone/dropbearmulti" "$root/usr/bin/"
ln -s ../bin/dropbearmulti "$root/usr/sbin/dropbear"
for name in dbclient dropbearkey scp; do ln -s dropbearmulti "$root/usr/bin/$name"; done
ln -s dropbearmulti "$root/usr/bin/ssh"
for name in offload fbshell; do       # our own programs
  $target-gcc -Os -static -s -Wall -I"$work/build" -o "$root/usr/sbin/$name" "$here/src/$name.c"
done
cp "$keys/host_key" "$root/etc/dropbear/host_key"
cp "$keys/ssh_key.pub" "$root/etc/skel/.ssh/authorized_keys"
chmod 700 "$root/etc/skel/.ssh" "$root/etc/dropbear"
chmod 600 "$root/etc/skel/.ssh/authorized_keys" "$root/etc/dropbear/host_key"
fakeroot sh -c "chown -R 0:0 '$root' && mke2fs -q -t ext4 -b 4096 -L n1 -O ^metadata_csum,^orphan_file \
  -d '$root' '$work/n1.img' 32M"
e2fsck -fn "$work/n1.img" > /dev/null
ls -l "$work/n1.img"
