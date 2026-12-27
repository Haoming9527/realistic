"""Check, fingerprint and anonymize PNG pictures without external libraries."""

import hashlib
import struct
import zlib
from pathlib import Path

from .validation import require

PNG = b"\x89PNG\r\n\x1a\n"


def chunk(tag, data):
    return (
        struct.pack(">I", len(data))
        + tag
        + data
        + struct.pack(">I", zlib.crc32(tag + data))
    )


def unfilter(row, previous, stride, mode):
    """Undo the PNG row predictor before comparing pixel content."""
    require(0 <= mode <= 4, "Invalid PNG filter")
    if mode == 0:
        return
    for i, value in enumerate(row):
        left = row[i - stride] if i >= stride else 0
        above = previous[i]
        if mode == 1:
            prediction = left
        elif mode == 2:
            prediction = above
        elif mode == 3:
            prediction = (left + above) // 2
        else:
            corner = previous[i - stride] if i >= stride else 0
            p = left + above - corner
            a, b, c = abs(p - left), abs(p - above), abs(p - corner)
            prediction = left if a <= b and a <= c else above if b <= c else corner
        row[i] = (value + prediction) & 255


def picture(path):
    """Repack one flattened, display-ready PNG with only essential chunks."""
    data = Path(path).read_bytes()
    require(data.startswith(PNG) and data[12:16] == b"IHDR", "Expected a PNG still")
    offset, compressed = len(PNG), bytearray()
    while True:
        length, tag = struct.unpack_from(">I4s", data, offset)
        end = offset + 8 + length
        crc = struct.unpack_from(">I", data, end)[0]
        body = data[offset + 8 : end]
        require(crc == zlib.crc32(tag + body), "PNG checksum mismatch")
        if tag == b"IHDR":
            require(offset == len(PNG), "Duplicate PNG header")
            w, h, depth, color, compression, filtering, interlace = struct.unpack(
                ">IIBBBBB", body
            )
            require(
                0 < w * h <= 64_000_000, "Invalid picture size or over 64 megapixels"
            )
            require(
                depth in (8, 16)
                and color in (2, 6)
                and not (compression or filtering or interlace),
                "Export a non-interlaced 8 or 16 bit RGB or opaque RGBA PNG",
            )
        elif tag == b"IDAT":
            compressed.extend(body)
        elif tag == b"IEND":
            require(not body and end + 4 == len(data), "Expected one complete PNG")
            break
        else:
            require(
                tag not in (b"acTL", b"fcTL", b"fdAT", b"tRNS")
                and (tag == b"PLTE" or tag[:1].islower()),
                "Use a flattened, static PNG",
            )
        offset = end + 4

    sample = depth // 8
    stride = (4 if color == 6 else 3) * sample
    pitch = w * stride + 1
    decoder = zlib.decompressobj()
    raw = decoder.decompress(compressed, h * pitch + 1)
    require(
        len(raw) == h * pitch and decoder.eof and not decoder.unused_data,
        "Invalid PNG raster",
    )
    previous = bytes(pitch - 1)
    output, digest = bytearray(), hashlib.sha256()
    for start in range(0, len(raw), pitch):
        row = bytearray(raw[start + 1 : start + pitch])
        unfilter(row, previous, stride, raw[start])
        previous = row
        if color == 6:
            rgb = bytearray(w * sample * 3)
            for i in range(sample * 3):
                rgb[i :: sample * 3] = row[i::stride]
            for i in range(sample * 3, stride):
                require(
                    row[i::stride] == b"\xff" * w, "Flatten transparent pixels first"
                )
            row = rgb
        output.append(0)
        output.extend(row)
        if depth == 8:
            # An 8-bit sample and its exact 16-bit expansion have the same identity.
            expanded = bytearray(len(row) * 2)
            expanded[::2] = expanded[1::2] = row
            row = expanded
        digest.update(row)
    header = struct.pack(">IIBBBBB", w, h, depth, 2, 0, 0, 0)
    clean = (
        PNG
        + chunk(b"IHDR", header)
        + chunk(b"IDAT", zlib.compress(output))
        + chunk(b"IEND", b"")
    )
    return [w, h], digest.hexdigest(), clean
