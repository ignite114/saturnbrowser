"""Shrinks the bundled emoji fonts to their vector COLR glyphs.

  python saturn/scripts/strip_emoji_fonts.py

Reads saturn/emoji/fonts-src/*.ttf (as downloaded) and writes
<chromium src>/chrome/app/saturn_fonts/emoji/<name>.ttf without the 'SVG ',
'CBDT' and 'CBLC' tables: Saturn draws COLR (v0/v1) only, so those copies of
every glyph are dead weight. Plain sfnt rewrite, no fontTools needed.
"""
import os
import struct
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
SRC = os.path.join(ROOT, 'emoji', 'fonts-src')
src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
    ROOT, '..', 'ungoogled-chromium-windows', 'build', 'src')
OUT = os.path.join(src, 'chrome', 'app', 'saturn_fonts', 'emoji')
DROP = {b'SVG ', b'CBDT', b'CBLC', b'DSIG'}
# Downloaded file -> bundled file.
FONTS = {
    'FluentEmojiColor.ttf': 'FluentEmoji.ttf',
    'FluentEmojiFlat.ttf': 'FluentEmojiFlat.ttf',
    'NotoColorEmoji.ttf': 'NotoColorEmoji.ttf',
    'Twemoji.Mozilla.ttf': 'Twemoji.ttf',
}
LICENSES = ['LICENSE-Fluent.txt', 'LICENSE-Noto-OFL.txt', 'LICENSE-Twemoji.md']


def checksum(data):
    data += b'\0' * (-len(data) % 4)
    return sum(struct.unpack('>%dI' % (len(data) // 4), data)) & 0xFFFFFFFF


def strip(data):
    version, n = struct.unpack('>IH', data[:6])
    tables = []
    for i in range(n):
        tag, _, off, length = struct.unpack('>4sIII', data[12 + 16 * i:28 + 16 * i])
        if tag not in DROP:
            tables.append((tag, bytearray(data[off:off + length])))
    tables.sort()
    for tag, body in tables:
        if tag == b'head':
            body[8:12] = b'\0\0\0\0'  # checkSumAdjustment, set below
    n = len(tables)
    p = 1
    while p * 2 <= n:
        p *= 2
    header = struct.pack('>IHHHH', version, n, p * 16, p.bit_length() - 1,
                         n * 16 - p * 16)
    offset = 12 + 16 * n
    directory = b''
    bodies = b''
    for tag, body in tables:
        directory += struct.pack('>4sIII', tag, checksum(bytes(body)), offset,
                                 len(body))
        padded = bytes(body) + b'\0' * (-len(body) % 4)
        bodies += padded
        offset += len(padded)
    out = bytearray(header + directory + bodies)
    adjust = (0xB1B0AFBA - checksum(bytes(out))) & 0xFFFFFFFF
    head_off = next(struct.unpack('>I', out[12 + 16 * i + 8:12 + 16 * i + 12])[0]
                    for i in range(n) if out[12 + 16 * i:16 + 16 * i] == b'head')
    out[head_off + 8:head_off + 12] = struct.pack('>I', adjust)
    return bytes(out)


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, target in FONTS.items():
        data = open(os.path.join(SRC, name), 'rb').read()
        out = strip(data)
        open(os.path.join(OUT, target), 'wb').write(out)
        print('%s: %.1f MB -> %.1f MB' % (target, len(data) / 1e6,
                                          len(out) / 1e6))
    for name in LICENSES:
        open(os.path.join(OUT, name), 'wb').write(
            open(os.path.join(SRC, name), 'rb').read())


main()
