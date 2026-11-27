"""Index and unpack graphics resources from a local Fortune Street Wii dump."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import struct
import subprocess
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

DEFAULT_OUTPUT = Path(__file__).resolve().parents[1] / ".runtime/fortune-street-graphics"
BOARD_IDS = tuple(f"bg{number:03}" for number in (*range(1, 10), *range(101, 110)))
SHARED_ARCHIVES = (
    "game/game_board.cmpres",
    "game/langEN/game_board_EN.cmpres",
    "chara/ch_nt_mro.brres",
)
MAX_ARCHIVE_SIZE = 256 * 1024 * 1024

# File offsets for the supplied US release, verified against its GameBcamera symbols.
US_DOL_SIZE = 4_919_008
US_DOL_SHA256 = "278da1f603163eaff49e8b59b312af5e4b8b14e265c0d92fa1bf473f0ca1e3c2"
US_PLANAR_CAMERA_TABLE = 0x44F5E8


class ImportFormatError(ValueError):
    """A source asset does not match the expected file format."""


def decompress_lz11(data: bytes) -> bytes:
    if len(data) < 4 or data[0] != 0x11:
        raise ImportFormatError("missing LZ11 header")
    size = int.from_bytes(data[1:4], "little")
    position = 4
    if not size:
        if len(data) < 8:
            raise ImportFormatError("truncated extended LZ11 header")
        size = int.from_bytes(data[4:8], "little")
        position = 8
    if not 0 < size <= MAX_ARCHIVE_SIZE:
        raise ImportFormatError(f"invalid LZ11 expanded size ({size} bytes)")

    output = bytearray()
    try:
        while len(output) < size:
            flags = data[position]
            position += 1
            for shift in range(7, -1, -1):
                if len(output) == size:
                    break
                first = data[position]
                position += 1
                if not flags & (1 << shift):
                    output.append(first)
                    continue

                second = data[position]
                position += 1
                marker = first >> 4
                if marker == 0:
                    length = ((first & 0xF) << 4 | second >> 4) + 0x11
                    distance = ((second & 0xF) << 8 | data[position]) + 1
                    position += 1
                elif marker == 1:
                    third = data[position]
                    length = ((first & 0xF) << 12 | second << 4 | third >> 4) + 0x111
                    distance = ((third & 0xF) << 8 | data[position + 1]) + 1
                    position += 2
                else:
                    length = marker + 1
                    distance = ((first & 0xF) << 8 | second) + 1

                if distance > len(output) or len(output) + length > size:
                    raise ImportFormatError("LZ11 back-reference exceeds output bounds")
                start = len(output) - distance
                block = output[start : start + min(length, distance)]
                copies, remainder = divmod(length, len(block))
                output.extend(block * copies + block[:remainder])
    except IndexError as exc:
        raise ImportFormatError("truncated LZ11 payload") from exc
    return bytes(output)


def read_dictionary(data: bytes, position: int, limit: int) -> list[tuple[str, int]]:
    if position < 0 or position + 24 > limit:
        raise ImportFormatError("BRRES dictionary header exceeds root bounds")
    size, count = struct.unpack_from(">II", data, position)
    if size != 8 + 16 * (count + 1) or position + size > limit:
        raise ImportFormatError("invalid BRRES dictionary size")

    entries = []
    names = set()
    # The first 16-byte entry is the lookup tree sentinel.
    for item in range(position + 24, position + size, 16):
        name_delta, entry_delta = struct.unpack_from(">ii", data, item + 8)
        name_offset = position + name_delta
        if not 4 <= name_offset < len(data):
            raise ImportFormatError("BRRES dictionary name offset exceeds file bounds")
        name_size = struct.unpack_from(">I", data, name_offset - 4)[0]
        name_end = name_offset + name_size
        if not name_size or name_end >= len(data) or data[name_end] != 0:
            raise ImportFormatError("invalid BRRES dictionary name length")
        name = data[name_offset:name_end].decode("utf-8", errors="surrogateescape")
        if "\0" in name or name in names:
            raise ImportFormatError("invalid or duplicate BRRES dictionary name")
        names.add(name)
        entries.append((name, position + entry_delta))
    return entries


def index_brres(data: bytes) -> list[dict]:
    if len(data) < 24 or data[:6] != b"bres\xfe\xff":
        raise ImportFormatError("missing big-endian BRRES header")
    size, root, section_count = struct.unpack_from(">IHH", data, 8)
    if size != len(data) or not 16 <= root <= size - 8:
        raise ImportFormatError("invalid BRRES file size or root offset")
    if data[root : root + 4] != b"root":
        raise ImportFormatError("missing BRRES root section")
    root_end = root + struct.unpack_from(">I", data, root + 4)[0]
    if root_end > size:
        raise ImportFormatError("BRRES root section exceeds file bounds")

    groups = []
    for group_name, group_offset in read_dictionary(data, root + 8, root_end):
        if group_offset < root + 8:
            raise ImportFormatError("BRRES resource dictionary precedes root dictionary")
        entries = []
        for entry_name, offset in read_dictionary(data, group_offset, root_end):
            if not root_end <= offset <= size - 8:
                raise ImportFormatError("BRRES section offset exceeds file bounds")
            magic, length = struct.unpack_from(">4sI", data, offset)
            if not magic.isalnum() or length < 8 or offset + length > size:
                raise ImportFormatError("invalid BRRES resource section")
            entries.append(
                {
                    "name": entry_name,
                    "type": magic.decode("ascii"),
                    "offset": offset,
                    "size": length,
                }
            )
        groups.append({"name": group_name, "count": len(entries), "entries": entries})
    if 1 + sum(group["count"] for group in groups) != section_count:
        raise ImportFormatError("BRRES header section count differs from resource dictionaries")
    return groups


def board_sources(board_id: str) -> dict[str, str]:
    return {
        "background": f"bg/{board_id}.cmpres",
        "english_background": f"bg/langEN/{board_id}_EN.cmpres",
        "scene": f"scene/{board_id}.scene",
    }


def output_name(relative: str) -> str:
    path = Path(relative)
    return path.with_suffix(".brres").as_posix() if path.suffix == ".cmpres" else path.as_posix()


def git_status(path: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", "-C", str(path), *args], check=False, capture_output=True, text=True
    )


def validate_output(source: Path, output: Path) -> None:
    if output.is_relative_to(source) or source.is_relative_to(output):
        raise ValueError("output directory overlaps the source directory")
    if output.exists():
        raise ValueError(f"output directory already exists: {output}")
    validate_git_location(output)


def validate_git_location(output: Path) -> None:
    # Check every enclosing checkout, including the outer checkout of a nested worktree.
    checked = set()
    for ancestor in output.parents:
        if not ancestor.is_dir() or not (ancestor / ".git").exists():
            continue
        root = git_status(ancestor, "rev-parse", "--show-toplevel")
        if root.returncode:
            raise ValueError(f"could not validate Git output location: {root.stderr.strip()}")
        checkout = Path(root.stdout.strip())
        if checkout in checked:
            continue
        checked.add(checkout)
        target = output.relative_to(checkout).as_posix()
        tracked = git_status(checkout, "ls-files", "--", f":(literal){target}")
        ignored = git_status(checkout, "check-ignore", "-q", "--", f"{target}/")
        if tracked.returncode or tracked.stdout or ignored.returncode:
            raise ValueError(f"output directory must be Git-ignored inside {checkout}: {output}")


@contextmanager
def staged_output(output: Path) -> Iterator[Path]:
    """Publish a generated asset directory only after all of its files are ready."""
    output.parent.mkdir(parents=True, exist_ok=True)
    staging_parent = output.parent
    try:
        validate_git_location(staging_parent / ".fortune-street-staging")
    except ValueError:
        # A custom destination may have an ignore rule that excludes only its own name.
        staging_parent = Path(tempfile.gettempdir()).resolve()
    with tempfile.TemporaryDirectory(prefix=".fortune-street-", dir=staging_parent) as staging:
        staging_path = Path(staging)
        validate_git_location(staging_path)
        if staging_path.stat().st_dev != output.parent.stat().st_dev:
            raise ValueError("output and private staging must be on the same filesystem")
        publish = staging_path / "assets"
        publish.mkdir()
        yield publish
        os.rename(publish, output)


def export_asset(source: Path, destination: Path, relative: str) -> dict:
    path = Path(relative)
    if path.is_absolute() or ".." in path.parts:
        raise ValueError(f"asset must be a path relative to the dump's files directory: {relative}")
    if path.suffix not in {".cmpres", ".brres", ".scene"}:
        raise ValueError(f"unsupported asset extension: {relative}")
    source_asset = (source / path).resolve()
    if not source_asset.is_relative_to(source):
        raise ValueError(f"asset path resolves outside the dump's files directory: {relative}")
    try:
        data = source_asset.read_bytes()
        groups = None
        if path.suffix == ".scene":
            if data.split(b"\n", 1)[0].rstrip(b"\r") != b"Root:":
                raise ImportFormatError("missing scene root")
        else:
            if path.suffix == ".cmpres":
                data = decompress_lz11(data)
            groups = index_brres(data)
    except (ImportFormatError, OSError) as exc:
        raise ValueError(f"{relative}: {exc}") from exc

    output = output_name(relative)
    target = destination / output
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("xb") as file:
        file.write(data)
    entry = {
        "source": path.as_posix(),
        "path": output,
        "format": "scene" if groups is None else "brres",
        "size": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
    }
    if groups is not None:
        entry.update(group_count=len(groups), groups=groups)
    return entry


def read_game_camera(dump: Path) -> dict | None:
    """Read the normal gameplay camera from the identified US executable."""
    path = (dump / "sys/main.dol").resolve()
    if not path.is_relative_to(dump) or not path.is_file() or path.stat().st_size != US_DOL_SIZE:
        return None
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != US_DOL_SHA256:
        return None

    fields = ("eye_distance", "elevation_degrees", "image_up_offset", "retention_per_30hz_frame")
    modes = {}
    for name, mode_id in (("avatar", 1), ("dice", 5)):
        values = struct.unpack_from(">4f", data, US_PLANAR_CAMERA_TABLE + mode_id * 16)
        modes[name] = {"mode_id": mode_id, **dict(zip(fields, values, strict=True))}
    return {
        "source": "sys/main.dol",
        "sha256": US_DOL_SHA256,
        "board_geometry": "planar",
        "modes": modes,
        "projection": {
            key: struct.unpack_from(">f", data, offset)[0]
            for key, offset in (
                ("vertical_fov_degrees", 0x4AB7D4),
                ("near", 0x4AB7A8),
                ("far", 0x4AB7D8),
            )
        },
    }


def import_graphics(dump: Path, output: Path, assets: list[str]) -> dict:
    dump = dump.resolve()
    source = (dump / "files").resolve()
    output = output.resolve()
    if not source.is_dir():
        raise ValueError(f"expected an extracted dump with a files directory: {dump}")
    validate_output(dump, output)
    if output.is_relative_to(source) or source.is_relative_to(output):
        raise ValueError("output directory overlaps the source files directory")

    boards = {board_id: board_sources(board_id) for board_id in BOARD_IDS}
    defaults = [*SHARED_ARCHIVES, *(asset for board in boards.values() for asset in board.values())]
    selection = list(dict.fromkeys(Path(asset).as_posix() for asset in (assets or defaults)))
    if len(set(map(output_name, selection))) != len(selection):
        raise ValueError("selected assets would create the same output path")

    with staged_output(output) as publish:
        manifest = {
            "schema_version": 1,
            "asset_count": len(selection),
            "assets": [export_asset(source, publish, relative) for relative in selection],
            "boards": {
                board_id: {key: output_name(path) for key, path in board.items()}
                for board_id, board in boards.items()
                if all(path in selection for path in board.values())
            },
        }
        camera = read_game_camera(dump)
        if camera is not None:
            manifest["game_camera"] = camera
        (publish / "index.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Unpack and index graphics from a local Fortune Street Wii extract. By default "
            "exports the shared and English board archives, Mario, and the shared and English "
            "background archives and scene for each of the 18 standard boards."
        ),
        epilog=(
            "BRRES output retains complete models, textures, materials, and animations in "
            "their original resource format. Scenes are copied verbatim. Paths in index.json "
            "are relative to the output directory."
        ),
    )
    parser.add_argument("dump", type=Path, help="extracted VANILLA-FILES directory")
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help="new destination directory (default: checkout/.runtime/fortune-street-graphics)",
    )
    parser.add_argument(
        "--asset",
        action="append",
        default=[],
        metavar="PATH",
        help="select a path relative to the dump's files directory instead of the default set",
    )
    args = parser.parse_args()
    try:
        index = import_graphics(args.dump, args.output, args.asset)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(f"Imported {index['asset_count']} assets to {args.output.resolve() / 'index.json'}")


if __name__ == "__main__":
    main()
