import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

STORAGE_ROOT = Path("T:/")
CAM0_DIR = STORAGE_ROOT / "cam0"
CAM1_DIR = STORAGE_ROOT / "cam1"
OUT_DIR = STORAGE_ROOT / "videos"

FPS = 10
MAX_PAIR_DIFF_SEC = 120


def parse_ts(path: Path) -> datetime | None:
    try:
        return datetime.strptime(path.stem, "%Y%m%d_%H%M%S")
    except ValueError:
        return None


def get_day_frames(folder: Path, day_str: str) -> list[tuple[datetime, Path]]:
    if not folder.exists():
        return []
    frames = []
    for p in sorted(folder.glob(f"{day_str}_*.jpg")):
        ts = parse_ts(p)
        if ts:
            frames.append((ts, p))
    return frames


def pair_frames(
    f0: list[tuple[datetime, Path]], f1: list[tuple[datetime, Path]]
) -> list[tuple[Path, Path]]:
    pairs = []
    j = 0
    for ts0, p0 in f0:
        while j + 1 < len(f1) and abs((f1[j + 1][0] - ts0).total_seconds()) <= abs(
            (f1[j][0] - ts0).total_seconds()
        ):
            j += 1
        if j < len(f1) and abs((f1[j][0] - ts0).total_seconds()) <= MAX_PAIR_DIFF_SEC:
            pairs.append((p0, f1[j][1]))
    return pairs


def write_concat_file(paths: list[Path], out_path: Path, frame_dur: float) -> None:
    lines = []
    for p in paths:
        # Forward slashes avoid Windows backslash escaping issues in FFmpeg
        lines.append(f"file '{p.as_posix()}'")
        lines.append(f"duration {frame_dur:.6f}")
    if paths:
        lines.append(f"file '{paths[-1].as_posix()}'")
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    day_str = sys.argv[1] if len(sys.argv) > 1 else datetime.now().strftime("%Y%m%d")
    f0 = get_day_frames(CAM0_DIR, day_str)
    f1 = get_day_frames(CAM1_DIR, day_str)
    pairs = pair_frames(f0, f1)

    if not pairs:
        print(f"[{day_str}] No paired frames found (cam0={len(f0)}, cam1={len(f1)}).")
        return

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out_mp4 = OUT_DIR / f"timelapse_{day_str}.mp4"
    frame_dur = 1.0 / FPS

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        list0 = tmp_dir / "cam0.txt"
        list1 = tmp_dir / "cam1.txt"
        write_concat_file([p[0] for p in pairs], list0, frame_dur)
        write_concat_file([p[1] for p in pairs], list1, frame_dur)

        cmd = [
            "ffmpeg", "-y",
            "-f", "concat", "-safe", "0", "-i", str(list0),
            "-f", "concat", "-safe", "0", "-i", str(list1),
            "-filter_complex",
            "[0:v]scale=960:720[l];[1:v]scale=960:720[r];[l][r]hstack=inputs=2",
            "-c:v", "libx264",
            "-preset", "fast",
            "-crf", "20",
            "-pix_fmt", "yuv420p",
            "-r", str(FPS),
            str(out_mp4),
        ]
        print(f"[{day_str}] Stitching {len(pairs)} paired frames -> {out_mp4}")
        subprocess.run(cmd, check=True)
        print(f"[{day_str}] Done.")


if __name__ == "__main__":
    main()