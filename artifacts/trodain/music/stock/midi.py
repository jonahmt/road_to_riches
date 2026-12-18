"""Four-bar General MIDI export of Pocket Change, in quarter-note units."""

from collections import defaultdict
from pathlib import Path
from struct import pack

PPQ = 960
END = 16 * PPQ
# Zero-based channel and program numbers.
PARTS = {
    "sax": ("Alto sax", 0, 65),
    "trumpet": ("Trumpet", 1, 56),
    "trombone": ("Trombone", 2, 57),
    "bass": ("Upright bass", 3, 32),
    "keys": ("Upright piano", 4, 0),
    "kit": ("Drums", 9, None),
}
DRUMS = {"kick": 36, "snare": 38, "hat": 42, "ride": 51, "brush": 40, "stick": 37}


def _vlq(n):
    result = bytearray([n & 127])
    while n := n >> 7:
        result.append(128 | (n & 127))
    return bytes(reversed(result))


def _track(name, messages):
    data = bytearray(b"\0\xff\x03" + _vlq(len(name)) + name.encode("ascii"))
    tick = 0
    for at, _, message in sorted(messages):
        data.extend(_vlq(at - tick) + message)
        tick = at
    data.extend(_vlq(END - tick) + b"\xff\x2f\0")
    return b"MTrk" + pack(">I", len(data)) + data


def write(path, events):
    tempo = round(60_000_000 / 112).to_bytes(3, "big")
    conductor = [
        (0, 0, b"\xff\x51\x03" + tempo),
        (0, 1, b"\xff\x58\x04\x04\x02\x18\x08"),
    ]
    tracks = [_track("Pocket Change", conductor)]
    parts = {part: {} for part in PARTS}
    for inst, start, length, pitch, velocity, pan in events:
        if inst in DRUMS:
            inst, pitch = "kit", DRUMS[inst]
        tick = max(0, round(start * PPQ))
        if tick >= END or length <= 0 or velocity <= 0:
            continue
        stop = min(END, max(tick + 1, round((start + length) * PPQ)))
        # Merge simultaneous unisons before resolving overlaps.
        notes = parts[inst]
        pitch = int(pitch)
        if old := notes.get((tick, pitch)):
            stop, velocity = max(stop, old[0]), max(velocity, old[1])
        notes[tick, pitch] = stop, min(127, max(1, round(velocity))), pan

    for part, notes in parts.items():
        if not notes:
            continue
        name, ch, program = PARTS[part]
        messages = []
        if program is not None:
            messages.append((0, 0, bytes([0xC0 | ch, program])))
        # Work backwards to release any repeated pitch before it retriggers.
        next_attack = {}
        pans = defaultdict(list)
        for (tick, pitch), (stop, velocity, pan) in sorted(notes.items(), reverse=True):
            stop = min(stop, next_attack.get(pitch, END))
            next_attack[pitch] = tick
            messages.append((stop, 1, bytes([0x80 | ch, pitch, 0])))
            messages.append((tick, 3, bytes([0x90 | ch, pitch, velocity])))
            pans[tick].append(pan)
        previous = None
        for tick, chord in sorted(pans.items()):
            value = min(127, max(0, round(63.5 * (1 + sum(chord) / len(chord)))))
            if value != previous:
                messages.append((tick, 2, bytes([0xB0 | ch, 10, value])))
                previous = value
        tracks.append(_track(name, messages))

    header = pack(">4sIHHH", b"MThd", 6, 1, len(tracks), PPQ)
    Path(path).write_bytes(header + b"".join(tracks))
