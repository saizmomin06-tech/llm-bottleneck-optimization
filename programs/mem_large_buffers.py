"""Allocate a large buffer, touch every page, then make full copies of it."""
META = {"label": "memory", "difficulty": "obvious", "cause": "very large allocations and full copies; footprint and page faults dominate"}


def workload(scale):
    size = 80_000_000 * scale
    buf = bytearray(size)
    for i in range(0, size, 4096):
        buf[i] = i & 255
    copy1 = bytes(buf)
    copy2 = buf[::-1]
    return len(copy1) + copy2.count(b"\x01")
