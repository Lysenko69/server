#!/usr/bin/env python3
"""
mem_logger.py - log RAM / swap usage over time to a CSV (like `watch -n 1 free -h`).

Use it from another script:

    from mem_logger import MemLogger

    logger = MemLogger(output="mem_plunge.csv", interval=1.0, procs="fluent|cx|mpi")
    logger.start()
    try:
        ...  # your simulation
    finally:
        logger.stop()
        logger.plot()          # optional: saves mem_plunge.png

or as a context manager:

    with MemLogger("mem_plunge.csv"):
        ...

or from the command line:

    python3 mem_logger.py -i 2 -o run1.csv --procs "fluent|cx|mpi"
    python3 mem_logger.py --plot run1.csv
"""
import argparse
import csv
import os
import re
import sys
import threading
import time
from datetime import datetime


def read_meminfo():
    """Return /proc/meminfo values in MB."""
    info = {}
    with open("/proc/meminfo") as f:
        for line in f:
            key, val = line.split(":", 1)
            info[key] = int(val.split()[0]) / 1024.0  # kB -> MB
    return info


def proc_rss_mb(pattern):
    """Sum RSS (MB) and count of processes whose name matches the regex."""
    rx = re.compile(pattern)
    total_kb, count = 0, 0
    for pid in os.listdir("/proc"):
        if not pid.isdigit():
            continue
        try:
            name, rss = None, 0
            with open(f"/proc/{pid}/status") as f:
                for line in f:
                    if line.startswith("Name:"):
                        name = line.split()[1]
                    elif line.startswith("VmRSS:"):
                        rss = int(line.split()[1])
                        break
            if name and rx.search(name):
                total_kb += rss
                count += 1
        except (FileNotFoundError, ProcessLookupError, PermissionError):
            continue  # process ended while reading
    return total_kb / 1024.0, count


class MemLogger:
    """Background thread that appends one memory sample per `interval` seconds to a CSV."""

    def __init__(self, output="mem_log.csv", interval=1.0, procs=None, overwrite=True):
        self.output = output
        self.interval = interval
        self.procs = procs
        # overwrite=True: the first start() replaces any existing file.
        # Later stop()/start() cycles on the same object append to it.
        self._mode = "w" if overwrite else "a"
        self._stop_event = threading.Event()
        self._thread = None

    # ---- control ---------------------------------------------------------
    def start(self):
        if self._thread and self._thread.is_alive():
            return self
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()
        return self

    def stop(self):
        self._stop_event.set()
        if self._thread:
            self._thread.join(timeout=self.interval + 5)
        return self

    def __enter__(self):
        return self.start()

    def __exit__(self, *exc):
        self.stop()

    # ---- worker ----------------------------------------------------------
    def _run(self):
        header = ["time", "elapsed_s", "mem_total_MB", "mem_used_MB", "mem_avail_MB",
                  "swap_used_MB", "swap_total_MB"]
        if self.procs:
            header += ["proc_rss_MB", "proc_count"]

        folder = os.path.dirname(self.output)
        if folder:
            os.makedirs(folder, exist_ok=True)

        mode, self._mode = self._mode, "a"   # only the first open may overwrite
        new_file = mode == "w" or not os.path.exists(self.output) or os.path.getsize(self.output) == 0
        with open(self.output, mode, newline="") as f:
            w = csv.writer(f)
            if new_file:
                w.writerow(header)
                f.flush()
            t_start = time.time()
            while not self._stop_event.is_set():
                t0 = time.time()
                try:
                    m = read_meminfo()
                    used = m["MemTotal"] - m["MemAvailable"]
                    row = [
                        datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        round(t0 - t_start, 1),
                        round(m["MemTotal"]),
                        round(used),
                        round(m["MemAvailable"]),
                        round(m["SwapTotal"] - m["SwapFree"]),
                        round(m["SwapTotal"]),
                    ]
                    if self.procs:
                        rss, n = proc_rss_mb(self.procs)
                        row += [round(rss), n]
                    w.writerow(row)
                    f.flush()  # data stays on disk even if the machine gets OOM-killed
                except Exception as e:  # never let logging kill the simulation
                    print(f"[MemLogger] sample failed: {e}", file=sys.stderr)
                self._stop_event.wait(max(0.0, self.interval - (time.time() - t0)))

    # ---- plotting --------------------------------------------------------
    def plot(self, png=None):
        return plot_csv(self.output, png)


def plot_csv(csv_file, png=None):
    """Plot a log CSV (values in GB) and save it as a PNG. Needs pandas + matplotlib."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import pandas as pd

    df = pd.read_csv(csv_file, parse_dates=["time"])
    # Elapsed time from the first sample (works for old CSVs without elapsed_s too)
    secs = (df["time"] - df["time"].iloc[0]).dt.total_seconds()
    if secs.iloc[-1] >= 2 * 3600:
        x, unit = secs / 3600.0, "h"
    elif secs.iloc[-1] >= 2 * 60:
        x, unit = secs / 60.0, "min"
    else:
        x, unit = secs, "s"
    df = df.set_index(x.rename(f"elapsed time [{unit}]"))
    cols = [c for c in ("mem_used_MB", "swap_used_MB", "proc_rss_MB") if c in df]
    ax = (df[cols] / 1024.0).plot(figsize=(10, 5))
    ax.set_ylabel("GB")
    ax.set_xlim(left=0)
    ax.grid(True, alpha=0.3)
    png = png or os.path.splitext(csv_file)[0] + ".png"
    plt.tight_layout()
    plt.savefig(png, dpi=150)
    plt.close()
    print(f"Saved {png}")
    return png


def main():
    p = argparse.ArgumentParser(description="Log RAM/swap usage to a CSV.")
    p.add_argument("-i", "--interval", type=float, default=1.0, help="seconds between samples (default 1)")
    p.add_argument("-o", "--output", default="mem_log.csv", help="output CSV (default mem_log.csv)")
    p.add_argument("-d", "--duration", type=float, default=None, help="stop after this many seconds")
    p.add_argument("--procs", default=None, help="regex of process names to sum RSS for, e.g. 'fluent|cx|mpi'")
    p.add_argument("--plot", metavar="CSV", help="plot an existing CSV and exit")
    args = p.parse_args()

    if args.plot:
        plot_csv(args.plot)
        return

    logger = MemLogger(args.output, args.interval, args.procs).start()
    print(f"Logging to {args.output} every {args.interval}s (Ctrl+C to stop)")
    try:
        if args.duration:
            time.sleep(args.duration)
        else:
            while True:
                time.sleep(3600)
    except KeyboardInterrupt:
        pass
    finally:
        logger.stop()
        print("Stopped.")


if __name__ == "__main__":
    main()