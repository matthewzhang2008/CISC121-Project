"""Small shaded sprites drawn at display resolution. No image package is required."""
import math
import struct
import zlib
import tkinter as tk

# Colours at the lit and shaded sides of each surface.
SURFACES = {
    "pod": ((225, 247, 255), (87, 154, 213)),
    "basketball": ((255, 193, 103), (203, 86, 28)),
    "snow": ((255, 255, 255), (153, 193, 216)),
}


def sphere_image(canvas, radius, surface):
    size = radius * 2 + 2
    light, dark = SURFACES[surface]
    scanlines = bytearray()
    for row in range(size):
        scanlines.append(0)  # PNG scanline with no filter
        for col in range(size):
            x = (col + 0.5 - size / 2) / radius
            y = (row + 0.5 - size / 2) / radius
            dist = math.hypot(x, y)
            coverage = min(1, max(0, (1 - dist) * radius + 0.5))
            if not coverage:
                scanlines.extend((0, 0, 0, 0))
                continue
            depth = math.sqrt(max(0, 1 - dist * dist))
            shade = max(0, min(1, 0.28 + 0.60*depth - 0.33*x - 0.45*y))
            seam = 0
            if surface == "basketball":
                seam_distance = min(abs(y), abs(math.hypot(x / 0.48, y) - 1) * 0.48)
                seam = min(0.72, max(0, 1.15 - seam_distance * radius))
            for bright, dim in zip(light, dark):
                scanlines.append(round((dim + (bright-dim)*shade) * (1-seam)))
            scanlines.append(round(255*coverage))

    def chunk(name, data):
        return struct.pack(">I", len(data)) + name + data + struct.pack(">I", zlib.crc32(name+data))

    header = struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(scanlines)) + chunk(b"IEND", b"")
    return tk.PhotoImage(master=canvas, data=png, format="png")
