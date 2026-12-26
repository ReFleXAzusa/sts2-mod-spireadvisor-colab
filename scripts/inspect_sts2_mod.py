"""Inspect any Slay the Spire 2 mod (.zip or directory): metadata, DLL hashes, and PCK localization."""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import struct
import zipfile
from pathlib import Path
from typing import Any


def parse_pck_localization(data: bytes) -> dict[str, dict[str, Any]]:
    """Extract eng / zhs JSON localization tables from a Godot PCK v2/v3 buffer."""
    out: dict[str, dict[str, Any]] = {}
    f = io.BytesIO(data)
    if f.read(4) != b"GDPC":
        return out
    ver, _maj, _min, _pat, _flags = struct.unpack("<5I", f.read(20))
    file_base = struct.unpack("<Q", f.read(8))[0]
    if ver >= 3:
        dir_ofs = struct.unpack("<Q", f.read(8))[0]
        f.seek(dir_ofs)
    else:
        f.seek(32 + 64)
    n_files = struct.unpack("<I", f.read(4))[0]
    for _ in range(n_files):
        plen = struct.unpack("<I", f.read(4))[0]
        path = f.read(plen).rstrip(b"\x00").decode("utf-8", "ignore")
        ofs, sz = struct.unpack("<QQ", f.read(16))
        f.read(20)  # md5 (16) + flags (4)
        low = path.lower()
        if low.endswith(".json") and "/localization/" in low and ("/eng/" in low or "/zhs/" in low):
            pos = f.tell()
            f.seek(file_base + ofs)
            try:
                tbl = json.loads(f.read(sz).decode("utf-8", "ignore"))
                if isinstance(tbl, dict):
                    out[path] = tbl
            except ValueError:
                pass
            f.seek(pos)
    return out


def inspect_mod(target: Path) -> dict[str, Any]:
    files: dict[str, bytes] = {}
    if target.is_file() and target.suffix.lower() == ".zip":
        with zipfile.ZipFile(target) as zf:
            for info in zf.infolist():
                if not info.is_dir():
                    files[info.filename] = zf.read(info.filename)
    elif target.is_dir():
        for p in target.rglob("*"):
            if p.is_file():
                files[str(p.relative_to(target)).replace("\\", "/")] = p.read_bytes()
    else:
        raise FileNotFoundError(f"Mod path not found or unsupported: {target}")

    manifest: dict[str, Any] = {}
    dlls: list[dict[str, Any]] = []
    loc_summary: dict[str, dict[str, int]] = {}
    card_ids: list[str] = []
    relic_ids: list[str] = []
    power_ids: list[str] = []
    char_ids: list[str] = []
    potion_ids: list[str] = []
    event_ids: list[str] = []
    act_ids: list[str] = []
    encounter_ids: list[str] = []
    monster_ids: list[str] = []

    for name, raw in sorted(files.items()):
        low = name.lower()
        if low.endswith(".json") and "/" not in name.strip("/").split("/")[-1:]:
            try:
                d = json.loads(raw.decode("utf-8-sig"))
                if isinstance(d, dict) and "id" in d and "version" in d:
                    manifest = d
            except ValueError:
                pass
        elif low.endswith(".dll"):
            dlls.append({
                "path": name,
                "size": len(raw),
                "sha256": hashlib.sha256(raw).hexdigest(),
            })
        elif low.endswith(".pck"):
            locs = parse_pck_localization(raw)
            for lp, tbl in sorted(locs.items()):
                titles = [k[:-6] for k in tbl if k.endswith(".title")]
                loc_summary[lp] = {"keys": len(tbl), "titles": len(titles)}
                if "/eng/" in lp.lower():
                    fname = lp.lower().rsplit("/", 1)[-1]
                    if fname == "cards.json":
                        card_ids = sorted(titles)
                    elif fname == "relics.json":
                        relic_ids = sorted(titles)
                    elif fname == "powers.json":
                        power_ids = sorted(titles)
                    elif fname == "characters.json":
                        char_ids = sorted(titles)
                    elif fname == "potions.json":
                        potion_ids = sorted(titles)
                    elif fname == "events.json":
                        event_ids = sorted({k.split(".", 1)[0] for k in tbl})
                    elif fname == "acts.json":
                        act_ids = sorted({k.split(".", 1)[0] for k in tbl})
                    elif fname == "encounters.json":
                        encounter_ids = sorted({k.split(".", 1)[0] for k in tbl})
                    elif fname == "monsters.json":
                        monster_ids = sorted({k.split(".", 1)[0] for k in tbl})

    return {
        "source": str(target),
        "manifest": manifest,
        "dlls": dlls,
        "localization_tables": loc_summary,
        "counts": {
            "characters": len(char_ids),
            "cards": len(card_ids),
            "relics": len(relic_ids),
            "powers": len(power_ids),
            "potions": len(potion_ids),
            "events": len(event_ids),
            "acts": len(act_ids),
            "encounters": len(encounter_ids),
            "monsters": len(monster_ids),
        },
        "has_custom_content": {
            "events": bool(event_ids),
            "acts": bool(act_ids),
            "encounters": bool(encounter_ids),
            "monsters": bool(monster_ids),
            "potions": bool(potion_ids),
        },
        "characters": char_ids,
        "events": event_ids,
        "acts": act_ids,
        "encounters": encounter_ids,
        "monsters": monster_ids,
        "sample_cards": card_ids[:10],
        "sample_relics": relic_ids[:10],
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="Inspect an STS2 mod (.zip or folder)")
    ap.add_argument("mod_path", type=Path)
    ap.add_argument("--out", type=Path, default=None, help="Optional JSON output path")
    args = ap.parse_args()
    res = inspect_mod(args.mod_path)
    txt = json.dumps(res, ensure_ascii=False, indent=2)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(txt, encoding="utf-8")
        print(f"Saved mod inspection to {args.out}")
    print(f"Mod: {res['manifest'].get('name')} ({res['manifest'].get('id')}) v{res['manifest'].get('version')}")
    print(f"Dependencies: {res['manifest'].get('dependencies', [])}")
    print(f"DLLs: {[(d['path'], d['size'], d['sha256'][:16]) for d in res['dlls']]}")
    print(f"Counts (from eng .pck): {res['counts']} | Characters: {res['characters']}")


if __name__ == "__main__":
    main()
