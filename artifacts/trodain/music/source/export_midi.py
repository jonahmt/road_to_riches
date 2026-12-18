"""Standard MIDI file (format 1) export for Pennants in the Sun."""

from collections import defaultdict
from collections.abc import Iterable
from pathlib import Path
from struct import pack

Event = tuple[str, float, float, int, int, float]
Message = tuple[int, bytes]
PPQ = 960
EIGHTH = PPQ // 2
TITLE = "Pennants in the Sun"

# Zero-based channel and General MIDI program numbers. Channel 10 is the kit.
PARTS = {
    "flute": ("Flute", 0, 73),
    "clarinet": ("Clarinet", 1, 71),
    "horn": ("French horn", 2, 60),
    "trumpet": ("Trumpet", 3, 56),
    "strings": ("Strings", 4, 48),
    "cello": ("Cello", 5, 42),
    "pizz": ("Pizzicato strings", 6, 45),
    "bass": ("Double bass", 7, 43),
    "lute": ("Lute", 8, 24),  # Nylon-string guitar
    "harp": ("Harp", 10, 46),
    "bell": ("Glockenspiel", 11, 10),
    "kit": ("Percussion", 9, None),
}
# Low tom, side stick, tambourine, maracas and a cymbal for the bronze wash.
DRUMS = {"tabor": 45, "rim": 37, "tamb": 54, "shaker": 70, "roll": 49}


def _vlq(value: int) -> bytes:
    """Encode a delta time or metadata length as a MIDI variable-length quantity."""
    if not 0 <= value <= 0x0FFFFFFF:
        raise ValueError(f"Invalid MIDI delta or length: {value}")
    encoded = bytearray([value & 127])
    while value := value >> 7:
        encoded.append(128 | (value & 127))
    return bytes(reversed(encoded))


def _meta(kind: int, data: bytes) -> bytes:
    return bytes([255, kind]) + _vlq(len(data)) + data


def _track(name: str, messages: list[Message], end: int) -> bytes:
    body = bytearray(b"\x00" + _meta(3, name.encode()))
    previous = 0
    # Stable within a tick: program first, then release, pan and attack.
    for tick, message in sorted(messages, key=lambda item: item[0]):
        body.extend(_vlq(tick - previous))
        body.extend(message)
        previous = tick
    body.extend(_vlq(end - previous) + _meta(47, b""))
    return b"MTrk" + pack(">I", len(body)) + body


def write(
    path: str | Path, events: Iterable[Event], bars: int = 64, *, markers: bool = True
) -> None:
    """Write a 6/8 score. Times are in eighth notes and pan ranges from -1 to 1."""
    if bars <= 0:
        raise ValueError("Expected at least one bar")
    bar = 6 * EIGHTH
    end = bars * bar
    conductor = [
        (0, _meta(81, (600_000).to_bytes(3, "big"))),  # Quarter note = 100 bpm
        (0, _meta(88, bytes([6, 3, 36, 8]))),  # Dotted-quarter click
        (0, _meta(89, bytes([2, 0]))),
        (0, _meta(1, b"D major / D Mixolydian")),
    ]
    if markers:
        conductor.append((0, _meta(6, b"Introduction")))
        if bars > 4:
            conductor.append((4 * bar, _meta(6, b"Theme")))
        if bars > 8:
            conductor.append((8 * bar, _meta(6, b"Loop start")))
            conductor.append((end, _meta(6, b"Loop end")))
    tracks = [_track(TITLE, conductor, end)]

    # (start tick, pitch) -> (release tick, velocity, pan)
    parts: dict[str, dict[tuple[int, int], tuple[int, int, float]]] = defaultdict(dict)
    for inst, start, duration, midi, velocity, pan in events:
        part = inst.removesuffix("_short")
        if part in DRUMS:
            midi, part = DRUMS[part], "kit"
        if part not in PARTS or not 0 <= midi <= 127:
            raise ValueError(f"Unknown part or invalid pitch: {inst} {midi}")
        if duration <= 0 or velocity <= 0 or start + duration <= 0:
            continue
        tick = max(0, round(start * EIGHTH))
        if tick >= end:
            continue
        release = min(end, max(tick + 1, round((start + duration) * EIGHTH)))
        notes = parts[part]
        # Combine unison attacks across articulations into one sounding note.
        if (old := notes.get((tick, midi))) is not None:
            release = max(old[0], release)
            if old[1] > velocity:
                velocity, pan = old[1], old[2]
        notes[tick, midi] = release, min(127, velocity), pan

    for part, (name, channel, program) in PARTS.items():
        if part not in parts:
            continue
        messages: list[Message] = []
        if program is not None:
            messages.append((0, bytes([192 | channel, program])))
        last_pan = None
        active: dict[int, int] = {}
        # Pan is channel-wide, so use one center of balance per chord.
        pans: dict[int, list[float]] = defaultdict(list)
        for (tick, _), (_, _, pan) in parts[part].items():
            pans[tick].append(pan)
        for (tick, pitch), (release, velocity, _) in sorted(parts[part].items()):
            # Shorten a previous overlapping note before retriggering its pitch.
            if pitch in active:
                index = active[pitch]
                old_end, off = messages[index]
                messages[index] = min(old_end, tick), off
            if chord := pans.pop(tick, None):
                value = max(0, min(127, round((1 + sum(chord) / len(chord)) * 63.5)))
                if value != last_pan:
                    messages.append((tick, bytes([176 | channel, 10, value])))
                    last_pan = value
            messages.append((tick, bytes([144 | channel, pitch, velocity])))
            active[pitch] = len(messages)
            messages.append((release, bytes([128 | channel, pitch, 0])))
        tracks.append(_track(name, messages, end))

    header = pack(">4sIHHH", b"MThd", 6, 1, len(tracks), PPQ)
    Path(path).write_bytes(header + b"".join(tracks))
