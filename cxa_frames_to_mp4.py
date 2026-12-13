import argparse
import glob
import os
import re
import sys

import cv2

#### python cxa_frames_to_mp4.py plunge/frames/velocity_animation.cxa --output out.mp4 --fps 24 ####

FRAME_LINE_RE = re.compile(
    r"^\s*Frame\s+(\d+)\s+(\d+)\s+(\S+)\s+(\S+)\s*$", re.IGNORECASE
)


def parse_cxa(cxa_path):
    """Parse a .cxa file and return an ordered list of frame filenames."""
    frames = {}  # index -> filename
    with open(cxa_path, "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            m = FRAME_LINE_RE.match(line)
            if m:
                idx = int(m.group(1))
                filename = m.group(3)
                frames[idx] = filename

    if not frames:
        raise ValueError(f"No 'Frame <idx> ... <file.png> ...' lines found in {cxa_path}")

    ordered = [frames[i] for i in sorted(frames.keys())]
    return ordered


def resolve_frame_paths(filenames, frames_dir):
    paths = []
    missing = []
    for fname in filenames:
        candidate = os.path.join(frames_dir, fname) if frames_dir else fname
        if not os.path.isfile(candidate):
            # try matching just the basename inside frames_dir
            alt = os.path.join(frames_dir or ".", os.path.basename(fname))
            if os.path.isfile(alt):
                candidate = alt
            else:
                missing.append(fname)
                continue
        paths.append(candidate)

    if missing:
        raise FileNotFoundError(
            "Could not find these frames referenced by the .cxa file: "
            + ", ".join(missing)
        )
    return paths


def collect_frames_from_pattern(frames_dir, pattern):
    search = os.path.join(frames_dir, pattern)
    paths = sorted(glob.glob(search))
    if not paths:
        raise FileNotFoundError(f"No files matched pattern '{search}'")
    return paths


def build_mp4(frame_paths, output_path, fps):
    first = cv2.imread(frame_paths[0], cv2.IMREAD_COLOR)
    if first is None:
        raise IOError(f"Could not read first frame: {frame_paths[0]}")
    height, width = first.shape[:2]

    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(output_path, fourcc, fps, (width, height))
    if not writer.isOpened():
        raise IOError(f"Could not open video writer for {output_path}")

    try:
        for i, path in enumerate(frame_paths):
            img = cv2.imread(path, cv2.IMREAD_COLOR)
            if img is None:
                raise IOError(f"Could not read frame: {path}")
            if img.shape[:2] != (height, width):
                img = cv2.resize(img, (width, height))
            writer.write(img)
            print(f"[{i + 1}/{len(frame_paths)}] wrote {os.path.basename(path)}")
    finally:
        writer.release()


def main():
    parser = argparse.ArgumentParser(description="Build an MP4 from .cxa-listed PNG frames.")
    parser.add_argument("cxa", nargs="?", help="Path to the .cxa animation sequence file")
    parser.add_argument(
        "--frames-dir",
        default=None,
        help="Directory containing the PNG frames. Defaults to the .cxa file's own folder.",
    )
    parser.add_argument("--output", "-o", default="output.mp4", help="Output .mp4 path")
    parser.add_argument("--fps", type=float, default=24.0, help="Frames per second")
    parser.add_argument(
        "--pattern",
        default=None,
        help="If no .cxa given, glob pattern (e.g. 'velocity_animation_*.png') for frames",
    )
    args = parser.parse_args()

    if args.cxa:
        frames_dir = args.frames_dir or os.path.dirname(os.path.abspath(args.cxa))
        filenames = parse_cxa(args.cxa)
        frame_paths = resolve_frame_paths(filenames, frames_dir)
    elif args.pattern:
        frames_dir = args.frames_dir or "."
        frame_paths = collect_frames_from_pattern(frames_dir, args.pattern)
    else:
        parser.error("Provide either a .cxa file or --pattern to locate frames.")
        return

    print(f"Found {len(frame_paths)} frames. Encoding at {args.fps} fps -> {args.output}")
    build_mp4(frame_paths, args.output, args.fps)
    print("Done.")


if __name__ == "__main__":
    sys.exit(main())