#!/usr/bin/env python3
"""Lempel-Ziv-Storer-Szymanski (LZSS) compression — sliding window variant.

Unlike LZW, LZSS uses explicit (offset, length) back-references with a flag bit
distinguishing literals from matches. Foundation of DEFLATE/gzip/zlib.

Usage: python lempel_ziv.py [compress|decompress] [FILE]
       python lempel_ziv.py --test
"""

import sys, struct

WINDOW_SIZE = 4096    # 12-bit offset
LOOKAHEAD = 18        # max match length
MIN_MATCH = 3         # minimum match to encode as reference

def find_longest_match(data, pos, window_size=WINDOW_SIZE, max_length=LOOKAHEAD):
    """Find longest match in sliding window. Returns (offset, length) or None."""
    best_offset = 0
    best_length = 0
    start = max(0, pos - window_size)
    end = min(pos + max_length, len(data))

    for i in range(start, pos):
        length = 0
        while pos + length < end and data[i + length] == data[pos + length]:
            length += 1
            if i + length == pos:
                break  # avoid self-overlap for simplicity
        if length > best_length:
            best_length = length
            best_offset = pos - i

    if best_length >= MIN_MATCH:
        return (best_offset, best_length)
    return None

def compress(data):
    """Compress bytes using LZSS. Returns compressed bytes."""
    if isinstance(data, str):
        data = data.encode()

    tokens = []  # list of (is_literal, value)
    pos = 0
    while pos < len(data):
        match = find_longest_match(data, pos)
        if match:
            offset, length = match
            tokens.append((False, (offset, length)))
            pos += length
        else:
            tokens.append((True, data[pos]))
            pos += 1

    # Pack into bytes: groups of 8 tokens preceded by a flag byte
    output = bytearray()
    i = 0
    while i < len(tokens):
        flag_byte = 0
        group = []
        for bit in range(8):
            if i + bit < len(tokens):
                is_lit, val = tokens[i + bit]
                if is_lit:
                    flag_byte |= (1 << bit)
                    group.append(bytes([val]))
                else:
                    offset, length = val
                    # Pack: 12-bit offset + 4-bit length (length - MIN_MATCH)
                    packed = (offset << 4) | (length - MIN_MATCH)
                    group.append(struct.pack('>H', packed))
        output.append(flag_byte)
        for g in group:
            output.extend(g)
        i += 8

    return bytes(output)

def decompress(data):
    """Decompress LZSS compressed bytes."""
    output = bytearray()
    pos = 0
    while pos < len(data):
        flag_byte = data[pos]
        pos += 1
        for bit in range(8):
            if pos >= len(data):
                break
            if flag_byte & (1 << bit):
                # Literal
                output.append(data[pos])
                pos += 1
            else:
                # Reference
                if pos + 1 >= len(data):
                    break
                packed = struct.unpack('>H', data[pos:pos + 2])[0]
                pos += 2
                offset = packed >> 4
                length = (packed & 0xF) + MIN_MATCH
                start = len(output) - offset
                for i in range(length):
                    output.append(output[start + i])
    return bytes(output)

def compression_stats(original, compressed):
    orig_len = len(original)
    comp_len = len(compressed)
    ratio = comp_len / orig_len if orig_len > 0 else 0
    savings = (1 - ratio) * 100
    return {
        "original": orig_len,
        "compressed": comp_len,
        "ratio": round(ratio, 4),
        "savings_pct": round(savings, 2),
    }

# --- Tests ---

def test_roundtrip_simple():
    data = b"ABCABCABCABCABC"
    c = compress(data)
    d = decompress(c)
    assert d == data, f"Roundtrip failed: {d} != {data}"
    assert len(c) < len(data), f"No compression: {len(c)} >= {len(data)}"

def test_roundtrip_repeated():
    data = b"AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
    c = compress(data)
    d = decompress(c)
    assert d == data

def test_roundtrip_no_compression():
    data = bytes(range(256))  # all unique bytes, no matches
    c = compress(data)
    d = decompress(c)
    assert d == data

def test_roundtrip_lorem():
    data = (b"Lorem ipsum dolor sit amet, consectetur adipiscing elit. "
            b"Sed do eiusmod tempor incididunt ut labore et dolore magna aliqua. "
            b"Ut enim ad minim veniam, quis nostrud exercitation ullamco laboris.") * 3
    c = compress(data)
    d = decompress(c)
    assert d == data
    stats = compression_stats(data, c)
    assert stats["savings_pct"] > 20, f"Expected >20% savings, got {stats['savings_pct']}%"

def test_empty():
    assert decompress(compress(b"")) == b""

def test_single_byte():
    for b in [0, 127, 255]:
        assert decompress(compress(bytes([b]))) == bytes([b])

if __name__ == "__main__":
    args = sys.argv[1:]
    if "--test" in args or not args:
        test_roundtrip_simple()
        test_roundtrip_repeated()
        test_roundtrip_no_compression()
        test_roundtrip_lorem()
        test_empty()
        test_single_byte()
        print("All tests passed!")
    elif args[0] == "compress" and len(args) > 1:
        with open(args[1], "rb") as f:
            data = f.read()
        c = compress(data)
        stats = compression_stats(data, c)
        out = args[1] + ".lzss"
        with open(out, "wb") as f:
            f.write(c)
        print(f"Compressed {stats['original']}→{stats['compressed']} bytes ({stats['savings_pct']}% savings) → {out}")
    elif args[0] == "decompress" and len(args) > 1:
        with open(args[1], "rb") as f:
            data = f.read()
        d = decompress(data)
        out = args[1].replace(".lzss", ".out")
        with open(out, "wb") as f:
            f.write(d)
        print(f"Decompressed {len(data)}→{len(d)} bytes → {out}")
