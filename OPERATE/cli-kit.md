# POST-APOLLO // TOY BOX // CLI Kit

The executable is `bin/toybox-animation` in the Toy Box checkout. No changes
to a shell startup file, Kitty or Zellij configuration are needed. You can
call it by absolute path from any shell or terminal pane. Use Python 3.8+
on Linux; only the standard library is used.

## CLI

| Command | Behavior |
|---|---|
| `list` | List the included spinner, single-line bar, and two-line style names. |
| `frame <name> --elapsed-ms 200` | Deterministic upstream frame, no live cursor changes. |
| `frame <bar-or-toy> --done 3 --total 10` | Draw one measured bar or both rows of a toy; default 26 cells for bars. |
| `preview <name> --seconds 3` | Explicit simulated demonstration (0.1–60 seconds). |
| `progress <bar> 100` | Read one completed integer per stdin line, total 100. Outputs status to stderr. Exit 1 if input ends before completion, 2 on malformed bounds. |
| `run <spinner> -- <command> [args...]` | Run only the explicit caller-selected noninteractive argv. Preserve stdout and exit code; status uses stderr. |

The native process boundary never runs npm, downloads code, creates global
configuration or interprets shell syntax. `run` does not itself select
or authorize the command being passed in. It is a batch adapter, not a
terminal multiplexer: the child may detect that stdout/stderr are pipes
when interactive status is active. The overlay retires upon the first
child output; byte output then goes through its original stdout/stderr
stream unmodified rather than redrawing over a command's terminal UI.
Inherited stdin is not transformed. Direct interactive commands should
not be wrapped. Normal short-lived batch output is drained; detached
daemons holding inherited pipes are not supported.

SIGINT/SIGTERM/SIGHUP received by the CLI runner are forwarded to its
own child process group and cancellation returns 128 + signal. A
noncooperating group is retired after a two-second grace period.
The terminal status cursor is restored; two-line preview exits the
alternate screen. On ordinary exit the exact command status is
returned, including 127 for a missing command and 126 for launch failure.
No host service is stopped or signals sent outside the newly spawned
command group.

## Python API

Add Toy Box's `lib` directory to the importing project's Python path
(or use `PYTHONPATH=/path/to/Toy-Box/lib` for the invoking process only).
There is no installation step.

```python
from toybox_animation import spinner_frame, progress_frame, Spinner, Progress

# The pure renderers can be composed into another application or printed.
icon = spinner_frame("searching", elapsed_ms=200)
bar = progress_frame("hearts", completed=3, total=8)
top, bottom = progress_frame("sleigh", completed=3, total=8)

# Spinner lifetimes correspond to the real operation.
with Spinner("searching", "local records"):
    search_local_records()  # caller-owned function

with Progress("water", total=len(items)) as progress:
    for completed, item in enumerate(items, 1):
        process(item)  # caller-owned operation
        progress.update(completed)
```

The pure frame functions return the actual upstream drawings. Colors
can be enabled explicitly with `color=True` for pure progress strings;
the live terminal adapter decides from TTY and NO_COLOR. The single-line
live `Progress` advances the animation tick while holding the caller's
last real count. The two-line braille toys are available as exact rows
and in live preview, not in the one-line status container.

The context managers release their terminal ownership at normal exit
or on a raised exception. The importing application owns process-wide
signal policy; they deliberately do not replace it. Only one live
status context is allowed per importing Toy Box process. Do not write
uncoordinated terminal lines while holding a status context; use the
CLI batch-command adapter when preserving another process's output matters.

Terminal cell widths depend on fonts and terminal Unicode settings. Live
status clips to the available measured columns without cutting recognized
wide characters or SGR sequences; two-line toys retain the upstream
22-cell layout and clip in a narrow viewport. `TERM=dumb` or a non-TTY
stream writes plain text without cursor/alternate-screen controls.

## Custody / qualification

The third-party [MIT license and exact source provenance](../lib/vendor/cli_kit/PROVENANCE.md)
are separate from original Toy Box code. The imported slice is
drawings only; all other upstream tools are outside this initial release.

Run qualification from the checkout with existing Python:

```sh
python3 -B tests/test_toybox_animation.py
```

The tests call the actual checked-in executable through a Linux PTY and
pipes. They verify exact frame cycling/all style families, resize,
actual progress, no fake success, child output and exit code, Ctrl-C
and process-group retirement, signal cleanup and two-line preview
restoration. There is no access to actual user files or a live terminal
configuration.
