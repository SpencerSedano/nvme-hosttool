#!/usr/bin/env bash
# Boot the nvme-lab VM: Ubuntu 24.04 on virtio, plus one emulated NVMe drive to experiment on.
set -euo pipefail
cd "$(dirname "$0")/images"
exec qemu-system-x86_64 \
  -accel kvm -cpu host -m 4G -smp 4 \
  -drive file=ubuntu-os.qcow2,if=virtio \
  -drive file=seed.img,if=virtio,format=raw \
  -drive file=nvme-test.img,if=none,id=nvm,format=raw \
  -device nvme,serial=NVMELAB001,drive=nvm \
  -nic user,hostfwd=tcp::2222-:22 \
  -nographic
