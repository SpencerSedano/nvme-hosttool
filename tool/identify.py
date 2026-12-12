#!/usr/bin/env python3
"""Send NVMe Identify Controller (opcode 0x06, CNS=1) through Linux passthrough, without nvme-cli."""
import ctypes
import fcntl
import os
import struct
import sys


class NvmePassthruCmd(ctypes.Structure):
    """struct nvme_passthru_cmd from <linux/nvme_ioctl.h>. Field order and sizes must match exactly."""
    _fields_ = [
        ("opcode", ctypes.c_uint8),
        ("flags", ctypes.c_uint8),
        ("rsvd1", ctypes.c_uint16),
        ("nsid", ctypes.c_uint32),
        ("cdw2", ctypes.c_uint32),
        ("cdw3", ctypes.c_uint32),
        ("metadata", ctypes.c_uint64),
        ("addr", ctypes.c_uint64),
        ("metadata_len", ctypes.c_uint32),
        ("data_len", ctypes.c_uint32),
        ("cdw10", ctypes.c_uint32),
        ("cdw11", ctypes.c_uint32),
        ("cdw12", ctypes.c_uint32),
        ("cdw13", ctypes.c_uint32),
        ("cdw14", ctypes.c_uint32),
        ("cdw15", ctypes.c_uint32),
        ("timeout_ms", ctypes.c_uint32),
        ("result", ctypes.c_uint32),
    ]


assert ctypes.sizeof(NvmePassthruCmd) == 72, "struct layout doesn't match the kernel's"

# _IOWR('N', 0x41, struct nvme_passthru_cmd)
NVME_IOCTL_ADMIN_CMD = (3 << 30) | (ctypes.sizeof(NvmePassthruCmd) << 16) | (ord("N") << 8) | 0x41


def identify_controller(dev):
    buf = ctypes.create_string_buffer(4096)   # the controller writes its answer here

    cmd = NvmePassthruCmd()
    cmd.opcode = 0x06                     # Identify
    cmd.nsid = 0                          # not about a namespace
    cmd.addr = ctypes.addressof(buf)      # where to put the 4096 bytes
    cmd.data_len = 4096
    cmd.cdw10 = 0x01                      # CNS = 1: Identify Controller

    fd = os.open(dev, os.O_RDONLY)
    try:
        status = fcntl.ioctl(fd, NVME_IOCTL_ADMIN_CMD, cmd)
    finally:
        os.close(fd)

    # 0 = success. A positive number is an NVMe status code from the controller itself.
    if status != 0:
        sys.exit(f"Identify failed: NVMe status 0x{status:x}")
    return buf.raw


def hexdump(data, length):
    for off in range(0, length, 16):
        chunk = data[off:off + 16]
        hexpart = " ".join(f"{b:02x}" for b in chunk)
        text = "".join(chr(b) if 32 <= b < 127 else "." for b in chunk)
        print(f"{off:04x}  {hexpart:<48}  {text}")


def ascii_field(data, start, end):
    return data[start:end].decode("ascii", errors="replace").rstrip()


def main():
    dev = sys.argv[1] if len(sys.argv) > 1 else "/dev/nvme0"
    data = identify_controller(dev)

    print("Raw bytes 0x00-0x5f of the Identify Controller response:")
    hexdump(data, 0x60)
    print()

    vid, ssvid = struct.unpack_from("<HH", data, 0)   # '<' = little-endian, 'H' = 16-bit unsigned
    print(f"vid   : 0x{vid:04x}")
    print(f"ssvid : 0x{ssvid:04x}")
    print(f"sn    : {ascii_field(data, 4, 24)}")
    print(f"mn    : {ascii_field(data, 24, 64)}")
    print(f"fr    : {ascii_field(data, 64, 72)}")
    # EXERCISE: decode mdts (byte 77) and ver (bytes 80-83) yourself,
    # and print ver as major.minor.tertiary. Check them against `nvme id-ctrl`.


if __name__ == "__main__":
    main()
