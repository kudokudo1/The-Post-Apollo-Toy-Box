"""Toy Box terminal lifecycle around pinned MIT CLI Kit rendering primitives.

The third-party frames remain in vendor/cli_kit. This module performs no
network or installer activity. Only the explicit `run -- argv...` path starts
a caller-selected, noninteractive command.
"""
import argparse
import math
import os
import re
import selectors
import signal
import subprocess
import sys
import threading
import time
import unicodedata

from vendor.cli_kit import frames as kit

SPINNERS = tuple(kit.SPINNERS)
BARS = tuple(kit.BARS) + tuple(kit.TQDM) + tuple(kit.ZOO) + tuple(kit.BLOOD)
TOYS = tuple(kit.TOYS)
ALL = SPINNERS + BARS + TOYS
SGR = re.compile(r"(\x1b\[[0-9;]*m)")
CLEAR = "\r\x1b[2K"
HIDE, SHOW = "\x1b[?25l", "\x1b[?25h"
_RENDER_LOCK = threading.Lock()


def _detail(text):
    # Explicit user labels cannot write terminal control sequences.
    return "".join(c if unicodedata.category(c)[0] != "C" else " " for c in str(text))[:256]


def _nonnegative_int(value, label):
    if type(value) is not int or not 0 <= value <= 10**12:
        raise ValueError(f"{label} must be a nonnegative integer no larger than 1000000000000")
    return value


def _fraction(done, total):
    _nonnegative_int(done, "completed")
    if type(total) is not int or not 1 <= total <= 10**12 or done > total:
        raise ValueError("total must be 1–1000000000000 and completed cannot exceed total")
    return done / total


def _width(width):
    if type(width) is not int or not 24 <= width <= 120:
        raise ValueError("bar width must be 24–120 cells")
    return width


def spinner_frame(name, elapsed_ms=0):
    """Exact upstream frame and interval, sampled deterministically."""
    if name not in SPINNERS:
        raise ValueError(f"unknown spinner: {name}")
    _nonnegative_int(elapsed_ms, "elapsed_ms")
    _, interval, frames = kit.SPINNERS[name]
    return frames[(elapsed_ms // interval) % len(frames)]


def progress_frame(name, completed, total, width=26, elapsed_ms=0, color=False):
    """Exact upstream one-line bar, or both authored rows of a braille toy."""
    p = _fraction(completed, total)
    tick = _nonnegative_int(elapsed_ms, "elapsed_ms") * 30 // 1000
    _width(width)
    if name in BARS:
        return kit.bar(name, p, width, tick, color=color)
    if name in TOYS:
        return tuple(kit.toy(name, p, tick, color=color))
    raise ValueError(f"unknown progress style: {name}")


def _tty(out):
    return bool(out.isatty()) and os.environ.get("TERM", "dumb") != "dumb"


def _columns(out):
    try:
        return max(1, os.get_terminal_size(out.fileno()).columns)
    except (OSError, AttributeError, ValueError):
        return 80


def _fit(text, columns):
    """Clip visual cells without bisecting SGR or wide Unicode characters."""
    width, chunks, colored = 0, [], False
    for part in SGR.split(text):
        if SGR.fullmatch(part):
            chunks.append(part)
            colored = True
            continue
        for c in part:
            if unicodedata.category(c)[0] == "C":
                continue
            cells = 0 if unicodedata.combining(c) else 2 if unicodedata.east_asian_width(c) in ("W", "F") else 1
            if width + cells > columns:
                return "".join(chunks) + ("\x1b[0m" if colored else "")
            chunks.append(c)
            width += cells
    return "".join(chunks) + ("\x1b[0m" if colored else "")


class _Line:
    def __init__(self, out):
        self.out = out
        self.live = _tty(out)
        self.active = False

    def write(self, text):
        self.out.write(text)
        self.out.flush()

    def start(self):
        if self.live:
            self.active = True
            self.write(HIDE)

    def draw(self, text):
        if self.active:
            self.write(CLEAR + _fit(text, max(0, _columns(self.out) - 1)))

    def finish(self, text=None):
        try:
            if self.active:
                self.write(CLEAR + SHOW)
            if text is not None:
                self.write(text + "\n")
        finally:
            self.active = False


class Spinner:
    """One status line while the caller works; exceptions never say Done."""

    def __init__(self, name, detail="", out=None):
        if name not in SPINNERS:
            raise ValueError(f"unknown spinner: {name}")
        self.name, self.detail = name, _detail(detail)
        self.out = sys.stderr if out is None else out
        self.line = _Line(self.out)
        self.verb, self.interval, _ = kit.SPINNERS[name]
        self._stop = threading.Event()
        self._thread = None
        self._started = False

    def _render(self):
        start = time.monotonic()
        while not self._stop.is_set():
            frame = spinner_frame(self.name, int((time.monotonic() - start) * 1000))
            self.line.draw(f"{frame}  {self.verb} {self.detail}".rstrip())
            self._stop.wait(self.interval / 1000)

    def __enter__(self):
        if self._started or not _RENDER_LOCK.acquire(blocking=False):
            raise RuntimeError("Toy Box allows one active terminal status at a time")
        self._started = True
        try:
            if self.line.live:
                self.line.start()
                self._thread = threading.Thread(target=self._render, daemon=True)
                self._thread.start()
            else:
                self.line.write(f"{self.verb} {self.detail}".rstrip() + "\n")
            return self
        except BaseException:
            try:
                self.line.finish()
            finally:
                _RENDER_LOCK.release()
            raise

    def __exit__(self, exc_type, *_):
        try:
            self._stop.set()
            if self._thread is not None:
                self._thread.join()
            self.line.finish("Stopped" if exc_type else "Done")
        finally:
            _RENDER_LOCK.release()
        return False


class Progress:
    """Actual completed/total values; no invented progress or fake success."""

    def __init__(self, name, total, width=26, detail="", out=None):
        if name not in BARS:
            raise ValueError("live progress requires a single-line style; use frame/preview for two-line toys")
        _fraction(0, total)
        _width(width)
        self.name, self.total, self.width = name, total, width
        self.detail = _detail(detail)
        self.out = sys.stderr if out is None else out
        self.line = _Line(self.out)
        self.completed = 0
        self._start = time.monotonic()
        self._active = False
        self._stop = threading.Event()
        self._draw_lock = threading.Lock()
        self._thread = None

    def _draw(self):
        fraction = _fraction(self.completed, self.total)
        bar = progress_frame(self.name, self.completed, self.total, self.width,
                             int((time.monotonic() - self._start) * 1000),
                             color="NO_COLOR" not in os.environ)
        self.line.draw(f"{int(100 * fraction):3d}% {bar} {self.detail}".rstrip())

    def _render(self):
        while not self._stop.wait(.08):
            with self._draw_lock:
                self._draw()

    def __enter__(self):
        if self._active or not _RENDER_LOCK.acquire(blocking=False):
            raise RuntimeError("Toy Box allows one active terminal status at a time")
        self._active = True
        self._start = time.monotonic()
        self._stop.clear()
        try:
            self.line.start()
            self.update(0)
            if self.line.live:
                self._thread = threading.Thread(target=self._render, daemon=True)
                self._thread.start()
            return self
        except BaseException:
            try:
                self.line.finish()
            finally:
                self._active = False
                _RENDER_LOCK.release()
            raise

    def update(self, completed):
        if not self._active:
            raise RuntimeError("start the Progress context before updating")
        fraction = _fraction(completed, self.total)
        with self._draw_lock:
            self.completed = completed
            percent = int(100 * fraction)
            if self.line.live:
                self._draw()
            else:
                self.line.write(f"{completed}/{self.total} ({percent}%) {self.detail}".rstrip() + "\n")

    def __exit__(self, exc_type, *_):
        try:
            self._stop.set()
            if self._thread is not None:
                self._thread.join()
                self._thread = None
            done = exc_type is None and self.completed == self.total
            self.line.finish("Done" if done else f"Stopped at {self.completed}/{self.total}")
        finally:
            self._active = False
            _RENDER_LOCK.release()
        return False


def _preview(name, seconds, width, out):
    """Explicit demo, unlike Progress which renders caller-owned actual counts."""
    if not math.isfinite(seconds) or not .1 <= seconds <= 60:
        raise ValueError("preview duration must be .1–60 seconds")
    _width(width)
    if name not in ALL:
        raise ValueError(f"unknown animation: {name}")
    if not _tty(out):
        out.write(f"Preview: {name}\n")
        result = spinner_frame(name, 0) if name in SPINNERS else progress_frame(name, 50, 100, width)
        out.write(("\n".join(result) if isinstance(result, tuple) else result) + "\n")
        out.flush()
        return 0
    line = _Line(out)
    tall = name in TOYS
    start = time.monotonic()
    try:
        if tall:
            line.write("\x1b[?1049h" + HIDE)
        else:
            line.start()
        while True:
            elapsed = time.monotonic() - start
            ms = int(elapsed * 1000)
            done = min(1000, int(1000 * elapsed / seconds))
            if name in SPINNERS:
                line.draw(f"{spinner_frame(name, ms)}  PREVIEW // {name}")
            else:
                result = progress_frame(name, done, 1000, width, ms, color="NO_COLOR" not in os.environ)
                if tall:
                    columns = max(0, _columns(out) - 1)
                    line.write("\x1b[H\x1b[2J" + "\n".join(_fit(row, columns) for row in result))
                else:
                    line.draw(f"{done // 10:3d}% {result}  PREVIEW // {name}")
            if elapsed >= seconds:
                break
            time.sleep(.033)
    finally:
        if tall:
            line.write(SHOW + "\x1b[?1049l")
        else:
            line.finish()
    return 0


def _forward(process, signum):
    try:
        os.killpg(process.pid, signum)
    except ProcessLookupError:
        pass


def _run(name, argv, detail, out):
    """Batch command. Preserve argv and child output; stop overlay on first output."""
    if name not in SPINNERS or not argv or not argv[0]:
        raise ValueError("run requires a spinner and an explicit command after --")
    line = _Line(out)
    verb, interval, _ = kit.SPINNERS[name]
    detail = _detail(detail or os.path.basename(argv[0]))
    caught, saved = [], {}
    process = None
    poller = selectors.DefaultSelector()
    forwarded = None
    start = time.monotonic()
    output_seen = False

    def stop(signum, _frame):
        if not caught:
            caught.append(signum)

    try:
        for signum in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
            saved[signum] = signal.signal(signum, stop)
        interactive_status = line.live
        if interactive_status:
            line.start()
        else:
            line.write(f"{verb} {detail}\n")
        try:
            # An explicit argv only. No shell, no automatic commands.
            process = subprocess.Popen(argv, start_new_session=True,
                                       stdout=subprocess.PIPE if interactive_status else None,
                                       stderr=subprocess.PIPE if interactive_status else None)
        except FileNotFoundError:
            line.finish("Command not found")
            return 127
        except OSError:
            line.finish("Command could not be launched")
            return 126
        if interactive_status:
            for pipe, target in ((process.stdout, sys.stdout.fileno()), (process.stderr, sys.stderr.fileno())):
                os.set_blocking(pipe.fileno(), False)
                poller.register(pipe, selectors.EVENT_READ, target)
        stopped_at = None
        exit_at = None
        next_draw = 0.0
        while True:
            now = time.monotonic()
            if caught and forwarded is None:
                forwarded = caught[0]
                _forward(process, forwarded)
                stopped_at = now
            if stopped_at is not None and now - stopped_at > 2:
                _forward(process, signal.SIGKILL)
                stopped_at = None
            if interactive_status and not output_seen and now >= next_draw:
                frame = spinner_frame(name, int((now - start) * 1000))
                line.draw(f"{frame}  {verb} {detail}")
                next_draw = now + interval / 1000
            # Observe exit without reap: keep the child PID/PGID reserved
            # until any explicit cancellation cleanup has finished.
            exited = os.waitid(os.P_PID, process.pid, os.WEXITED | os.WNOHANG | os.WNOWAIT) is not None
            if exited and exit_at is None:
                exit_at = now
            if exited and (not poller.get_map() or now - exit_at > 2):
                # Do not wait indefinitely for an unrelated daemon that kept a pipe.
                break
            if poller.get_map():
                for key, _ in poller.select(.05):
                    try:
                        chunk = os.read(key.fileobj.fileno(), 65536)
                    except BlockingIOError:
                        continue
                    if not chunk:
                        poller.unregister(key.fileobj)
                    else:
                        if not output_seen:
                            line.finish()
                            output_seen = True
                        # Relay bytes exactly on their original stdout/stderr streams.
                        view = memoryview(chunk)
                        while view:
                            written = os.write(key.data, view)
                            view = view[written:]
            else:
                time.sleep(.05)
        if forwarded is not None:
            # The leader is not reaped yet. Retire its owned group before
            # allowing its PID to be reused, even if it exited ahead of children.
            _forward(process, signal.SIGKILL)
        rc = process.wait()
        if forwarded is not None:
            rc = 128 + forwarded
        elif rc < 0:
            rc = 128 - rc
        if not output_seen:
            line.finish("Done" if rc == 0 else f"Exit {rc}")
        return rc
    finally:
        try:
            if process is not None and process.returncode is None:
                _forward(process, signal.SIGKILL)
                process.wait()
            if process is not None:
                for pipe in (process.stdout, process.stderr):
                    if pipe is not None:
                        pipe.close()
            if line.active:
                line.finish()
        finally:
            poller.close()
            for signum, handler in saved.items():
                signal.signal(signum, handler)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Post Apollo Toy Box // local CLI Kit animations")
    sub = parser.add_subparsers(dest="mode", required=True)
    sub.add_parser("list", help="List locally vendored styles")
    frame = sub.add_parser("frame", help="One deterministic frame; no terminal mutation")
    frame.add_argument("name", choices=ALL)
    frame.add_argument("--done", type=int, default=50)
    frame.add_argument("--total", type=int, default=100)
    frame.add_argument("--elapsed-ms", type=int, default=0)
    frame.add_argument("--width", type=int, default=26)
    preview = sub.add_parser("preview", help="Explicit timed animation demonstration")
    preview.add_argument("name", choices=ALL)
    preview.add_argument("--seconds", type=float, default=3)
    preview.add_argument("--width", type=int, default=26)
    progress = sub.add_parser("progress", help="Read actual completed item counts from stdin")
    progress.add_argument("name", choices=BARS)
    progress.add_argument("total", type=int)
    progress.add_argument("--width", type=int, default=26)
    progress.add_argument("--detail", default="")
    run = sub.add_parser("run", help="Run an explicit noninteractive batch command with a spinner")
    run.add_argument("name", choices=SPINNERS)
    run.add_argument("command", nargs=argparse.REMAINDER, help="-- command [arguments...]")
    raw = list(sys.argv[1:] if argv is None else argv)
    args = parser.parse_args(raw)
    try:
        if args.mode == "list":
            for name, names in (("SPINNERS", SPINNERS), ("BARS", BARS), ("TWO-LINE TOYS", TOYS)):
                print(f"{name} ({len(names)}) // " + ", ".join(names))
        elif args.mode == "frame":
            result = (spinner_frame(args.name, args.elapsed_ms) if args.name in SPINNERS
                      else progress_frame(args.name, args.done, args.total, args.width, args.elapsed_ms,
                                          color=_tty(sys.stdout) and "NO_COLOR" not in os.environ))
            print("\n".join(result) if isinstance(result, tuple) else result)
        elif args.mode == "preview":
            # SIGTERM/HUP cause the same finally-based terminal cleanup.
            def interrupted(signum, _frame):
                raise KeyboardInterrupt(signum)
            saved = {s: signal.signal(s, interrupted) for s in (signal.SIGTERM, signal.SIGHUP)}
            try:
                return _preview(args.name, args.seconds, args.width, sys.stdout)
            finally:
                for s, handler in saved.items():
                    signal.signal(s, handler)
        elif args.mode == "progress":
            def interrupted(signum, _frame):
                raise KeyboardInterrupt(signum)
            saved = {s: signal.signal(s, interrupted) for s in (signal.SIGTERM, signal.SIGHUP)}
            try:
                with Progress(args.name, args.total, args.width, args.detail) as status:
                    for row in sys.stdin:
                        if not re.fullmatch(r"[0-9]{1,13}\s*", row):
                            raise ValueError("progress expects one nonnegative integer per line")
                        status.update(int(row))
                return 0 if status.completed == status.total else 1
            finally:
                for s, handler in saved.items():
                    signal.signal(s, handler)
        else:
            if len(raw) < 4 or raw[2] != "--":
                raise ValueError("run requires an explicit -- before command arguments")
            return _run(args.name, raw[3:], "", sys.stderr)
    except KeyboardInterrupt as interrupted:
        return 128 + (interrupted.args[0] if interrupted.args else signal.SIGINT)
    except (ValueError, RuntimeError) as error:
        print(f"Toy Box: {_detail(error)}", file=sys.stderr)
        return 2
    return 0
