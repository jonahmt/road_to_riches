import struct
import unittest

from tools.fortune_street_ui import parse_brfnt, parse_brlyt, read_u8


def u8_one_file():
    root = 0x20
    count = 2
    names = root + count * 12
    strings = b"\0hello.bin\0"
    data_at = (names + len(strings) + 3) & ~3
    out = bytearray(data_at + 3)
    struct.pack_into(">IIII", out, 0, 0x55AA382D, root, 24 + len(strings), data_at)
    struct.pack_into(">III", out, root, 0x01000000, 0, count)
    struct.pack_into(">III", out, root + 12, 1, data_at, 3)
    out[names : names + len(strings)] = strings
    out[data_at:] = b"abc"
    return bytes(out)


def huf8_one_glyph_font():
    # One IA8 4×4 sheet, encoded as 32 zero bytes by a trivial HUF8 tree.
    huffman = bytes([0x28, 0x20, 0x00, 0x00, 0x01, 0x80, 0x00, 0x00]) + bytes(16)
    page = struct.pack(">I", len(huffman)) + huffman

    finf = bytearray(32)
    finf[:8] = b"FINF" + struct.pack(">I", 32)
    finf[8] = 1
    tglp = bytearray(48)
    tglp[:8] = b"TGLP" + struct.pack(">I", 48 + len(page))
    tglp[8:12] = bytes([1, 1, 1, 1])
    struct.pack_into(">I4H2HI", tglp, 12, 32, 1, 3, 1, 1, 4, 4, 96)
    tglp_block = bytes(tglp) + page

    cwdh = bytearray(19)
    cwdh[:8] = b"CWDH" + struct.pack(">I", 19)
    struct.pack_into(">HHI", cwdh, 8, 0, 0, 0)
    cwdh[16:19] = bytes([0, 1, 1])

    cmap = bytearray(22)
    cmap[:8] = b"CMAP" + struct.pack(">I", 22)
    struct.pack_into(">HHHHI", cmap, 8, 65, 65, 0, 0, 0)
    struct.pack_into(">H", cmap, 20, 0)
    blocks = bytes(finf) + tglp_block + bytes(cwdh) + bytes(cmap)
    header = b"RFNA" + bytes.fromhex("feff0104") + struct.pack(">IHH", 16 + len(blocks), 16, 4)
    return header + blocks


class UiExtractorTests(unittest.TestCase):
    def test_reads_u8_file(self):
        self.assertEqual(read_u8(u8_one_file()), {"hello.bin": b"abc"})

    def test_rejects_bad_u8(self):
        with self.assertRaisesRegex(ValueError, "not a U8"):
            read_u8(b"bad")

    def test_rejects_invalid_rlyt(self):
        with self.assertRaisesRegex(ValueError, "NW4R RLYT"):
            parse_brlyt(b"not a layout")

    def test_rejects_invalid_section_size(self):
        header = b"RLYT" + bytes.fromhex("feff000a") + struct.pack(">IHH", 24, 16, 1)
        with self.assertRaisesRegex(ValueError, "section size"):
            parse_brlyt(header + b"lyt1" + struct.pack(">I", 7))

    def test_decodes_huf8_font_sheet_and_ascii_metrics(self):
        font = parse_brfnt(huf8_one_glyph_font())
        self.assertEqual(font["format"], "RFNA")
        self.assertEqual(font["sheetData"], [bytes(32)])
        self.assertEqual(font["glyphs"]["A"], {
            "index": 0,
            "page": 0,
            "x": 0,
            "y": 0,
            "left": 0,
            "width": 1,
            "advance": 1,
        })


def test_reads_nested_pane_dimensions_and_position():
    def section(tag, payload):
        return tag + struct.pack(">I", len(payload) + 8) + payload

    def pane(name, x, width, height):
        payload = bytearray(68)
        payload[4 : 4 + len(name)] = name
        struct.pack_into(">3f", payload, 28, x, 30, 0)
        struct.pack_into(">4f", payload, 52, 1, 1, width, height)
        return section(b"pan1", payload)

    blocks = [
        pane(b"RootPane", 0, 640, 480),
        section(b"pas1", b""),
        pane(b"suit", -181, 17, 15),
        section(b"pae1", b""),
    ]
    body = b"".join(blocks)
    header = (
        b"RLYT" + bytes.fromhex("feff000a") + struct.pack(">IHH", 16 + len(body), 16, len(blocks))
    )
    root, suit = parse_brlyt(header + body)["panes"]
    assert root["size"] == [640, 480]
    assert suit["parent"] == "RootPane"
    assert suit["translation"] == [-181, 30, 0]
    assert suit["size"] == [17, 15]
