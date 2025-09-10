#!/usr/bin/bash

set -ex

PF=KSW-

cat <<ORIGINAL
label: gpt
label-id: 1C57F416-89EB-48B8-B453-2485ACFA5164
device: swap.file
unit: sectors
first-lba: 34
last-lba: 102366
sector-size: 512

swap.file1 : start=        2048, size=       38912, type=0657FD6D-A4AB-43C4-84E5-0933C84B4F4F, uuid=1318BD06-374C-4068-9CA3-AE51A06810CB, name="swap-for-5634246af46441eebbe38e9f115"
ORIGINAL


dd if=/dev/zero of=swap.file bs=1M count=100

MACHINEID=$(systemd-id128 machine-id -P)

sfdisk swap.file <<EOF
label: gpt
unit: sectors

first : start=        2048, size=       38912, type=0657FD6D-A4AB-43C4-84E5-0933C84B4F4F, name="$PF$MACHINEID"
EOF

sudo losetup -v --show -P -f swap.file
ls /dev/loop*

sudo blkid
if sudo test -e "/dev/disk/by-partlabel/$PF$MACHINEID";
then
  echo "Yey. worked"
  mkswap "/dev/disk/by-partlabel/$PF$MACHINEID"
  swapon --discard "/dev/disk/by-partlabel/$PF$MACHINEID"
else
  echo "NOOOOOO"
fi

swapon --show

swapoff "/dev/disk/by-partlabel/$PF$MACHINEID"
sudo losetup -d $(sudo losetup -nO NAME -j swap.file)
