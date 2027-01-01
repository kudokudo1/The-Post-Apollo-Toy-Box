"""Native PTY and pure deterministic tests; no user shell, provider, or network."""
import hashlib
import io
import os
import fcntl
import pathlib
import pty
import select
import signal
import struct
import subprocess
import sys
import tempfile
import termios
import time
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
CLI = ROOT / "bin/toybox-animation"
sys.path.insert(0, str(ROOT / "lib"))
import toybox_animation as anim
from vendor.cli_kit import frames as kit

ENV = dict(os.environ, TERM="xterm-256color", PYTHONDONTWRITEBYTECODE="1")


def cli(*args, input=None):
    return subprocess.run([str(CLI), *args], input=input, capture_output=True,
                          env=ENV, timeout=10)


class Terminal:
    def __init__(self, args, stdout=None, stdin=None, columns=80, env=None):
        self.master, slave = pty.openpty()
        self.resize(columns)
        self.child = subprocess.Popen([str(CLI), *args], stdin=stdin or subprocess.DEVNULL,
                                      stdout=slave if stdout is None else stdout, stderr=slave,
                                      env=ENV if env is None else env, start_new_session=True)
        os.close(slave)
        self.data = b""

    def resize(self, columns):
        fcntl.ioctl(self.master, termios.TIOCSWINSZ, struct.pack("HHHH", 24, columns, 0, 0))

    def read(self, seconds=.2):
        until = time.monotonic() + seconds
        while time.monotonic() < until:
            if select.select([self.master], [], [], max(0, until-time.monotonic()))[0]:
                try:
                    data = os.read(self.master, 65536)
                except OSError:
                    break
                if not data:
                    break
                self.data += data
        return self.data

    def waitfor(self, needle, timeout=3):
        until = time.monotonic() + timeout
        while needle not in self.data and time.monotonic() < until:
            self.read(.1)
        assert needle in self.data, (needle,self.data)
        return self.data

    def __enter__(self):
        return self

    def __exit__(self, *_):
        if self.child.poll() is None:
            os.killpg(self.child.pid, signal.SIGKILL)
        self.child.wait(timeout=5)
        self.read(.1)
        os.close(self.master)
        for pipe in (self.child.stdout,self.child.stderr,self.child.stdin):
            if pipe is not None:
                pipe.close()


class AnimationTests(unittest.TestCase):
    def test_exact_vendored_styles_and_api(self):
        self.assertEqual((len(anim.SPINNERS), len(anim.BARS), len(anim.TOYS)), (34,52,10))
        for name in anim.SPINNERS:
            _, interval, frames = kit.SPINNERS[name]
            for i, frame in enumerate(frames):
                self.assertEqual(anim.spinner_frame(name,i*interval),frame)
                self.assertEqual(anim.spinner_frame(name,(i+len(frames))*interval),frame)
        for name in anim.BARS:
            for width in (24,26,120):
                for done in (0,25,75,100):
                    for elapsed in (0,500,12345):
                        got=anim.progress_frame(name,done,100,width,elapsed)
                        self.assertEqual(got,kit.bar(name,done/100,width,elapsed*30//1000,color=False))
                        self.assertNotIn("\x1b",got)
        for name in anim.TOYS:
            for done in (0,25,75,100):
                got=anim.progress_frame(name,done,100,elapsed_ms=500)
                self.assertEqual(got,tuple(kit.toy(name,done/100,15,color=False)))
                self.assertEqual(len(got),2)
                self.assertTrue(all(len(row)==22 for row in got))
        for args in (("water",-1,10),("water",11,10),("water",0,0),("water",0,10,4),
                     ("bad",0,10),("water",0,10,26,-1)):
            with self.assertRaises(ValueError):
                anim.progress_frame(*args)
        with self.assertRaises(ValueError):
            anim.spinner_frame("thinking",10**13)
        notice=(ROOT/"lib/vendor/cli_kit/LICENSE").read_bytes()
        self.assertIn(b"Copyright (c) 2026 Ben Gordon",notice)
        self.assertIn(b"THE SOFTWARE IS PROVIDED",notice)
        raw=(ROOT/"lib/vendor/cli_kit/frames.py").read_bytes()
        excerpt=raw[raw.index(b"# Every bar"):]
        self.assertEqual(hashlib.sha256(excerpt).hexdigest(),"d35d963e7ee4a2827a13462c1ef324f1fd14527650e9a148f64db90e3dccc3b8")
        self.assertEqual(hashlib.sha1(b"blob "+str(len(notice)).encode()+b"\x00"+notice).hexdigest(),"019c0811abcf1c4d8ddece593c225f838fcd7c1d")

    def test_non_tty_and_actual_progress(self):
        for args in (("list",),("frame","thinking"),("frame","hearts"),("frame","sleigh"),
                     ("preview","sleigh","--seconds",".1")):
            got=cli(*args)
            self.assertEqual(got.returncode,0,got.stderr)
            self.assertNotIn(b"\x1b",got.stdout+got.stderr)
        finished=cli("progress","water","5",input=b"2\n5\n")
        self.assertEqual(finished.returncode,0)
        self.assertEqual(finished.stdout,b"")
        self.assertIn(b"2/5 (40%)",finished.stderr)
        self.assertIn(b"5/5 (100%)",finished.stderr)
        self.assertIn(b"Done",finished.stderr)
        partial=cli("progress","hearts","5",input=b"2\n")
        self.assertEqual(partial.returncode,1)
        self.assertIn(b"Stopped at 2/5",partial.stderr)
        self.assertNotIn(b"Done",partial.stderr)
        invalid=cli("progress","hearts","5",input=b"6\n")
        self.assertEqual(invalid.returncode,2)
        self.assertNotIn(b"Done",invalid.stderr)
        with self.assertRaises(RuntimeError):
            with anim.Spinner("thinking",out=(out:=io.StringIO())):
                raise RuntimeError("fixture")
        self.assertEqual(out.getvalue(),"Thinking\nStopped\n")
        self.assertEqual(anim._detail("a\x1b[2J\nb"),"a [2J b")

    def test_exact_argv_exit_and_plain_streams(self):
        payload="literal ; $(not-run) | *"
        result=cli("run","compiling","--",sys.executable,"-c",
                   "import sys; sys.stdout.buffer.write(sys.argv[1].encode()+b'\\x00');sys.stderr.write('child error\\n');sys.exit(7)",payload)
        self.assertEqual(result.returncode,7,result.stderr)
        self.assertEqual(result.stdout,payload.encode()+b"\x00")
        self.assertIn(b"child error",result.stderr)
        self.assertIn(b"Exit 7",result.stderr)
        self.assertNotIn(b"\x1b",result.stderr)
        self.assertEqual(cli("run","thinking","--","/not-a-real-toybox-command").returncode,127)
        self.assertEqual(cli("run","thinking","echo","no").returncode,2)

    def test_pty_spinner_resize_and_cleanup(self):
        with Terminal(["run","searching","--",sys.executable,"-c","import time;time.sleep(1.5)"]) as term:
            term.waitfor(b"Searching")
            term.waitfor("●···".encode())
            term.waitfor("·●··".encode())
            term.resize(10)
            before=len(term.data)
            term.read(.35)
            # After resize, every new redraw is clipped to the smaller width.
            for row in term.data[before:].split(b"\r\x1b[2K")[1:]:
                raw=anim.SGR.sub("",row.decode(errors="ignore"))
                self.assertLessEqual(len(raw),9)
            self.assertEqual(term.child.wait(timeout=4),0)
            term.read(.2)
            self.assertIn(anim.SHOW.encode(),term.data)
            self.assertIn(b"Done",term.data)

    def test_pty_output_overlay_retires_and_exit_preserved(self):
        with Terminal(["run","thinking","--",sys.executable,"-c",
            "import time,sys;time.sleep(.3);sys.stdout.buffer.write(b'RAW\\x00DATA');sys.stdout.flush();sys.stderr.write('CHILD-LINE\\n');sys.exit(9)"],
            stdout=subprocess.PIPE) as term:
            term.waitfor(b"Thinking")
            term.waitfor(b"CHILD-LINE")
            self.assertEqual(term.child.wait(timeout=4),9)
            self.assertEqual(term.child.stdout.read(),b"RAW\x00DATA")
            self.assertIn(anim.SHOW.encode(),term.data)
            self.assertNotIn(b"Done",term.data)
            # The status redraw never writes over child text.
            self.assertNotIn(b"\x1b[2K",term.data.split(b"CHILD-LINE",1)[1])

    def test_pty_cancellation_and_alternate_screen(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/"pids"
            code=("import os,time,pathlib,sys,signal; "
                  "child=os.fork(); "
                  "signal.signal(signal.SIGINT,signal.SIG_IGN); "
                  "pathlib.Path(sys.argv[1]).write_text(str(os.getpid())+' '+str(child)) if child else None; "
                  "time.sleep(60)")
            with Terminal(["run","thinking","--",sys.executable,"-c",code,str(p)]) as term:
                term.waitfor(b"Thinking")
                until=time.monotonic()+3
                while not p.exists() and time.monotonic()<until:
                    time.sleep(.03)
                self.assertTrue(p.exists())
                leader,descendant=map(int,p.read_text().split())
                term.child.send_signal(signal.SIGINT)
                self.assertEqual(term.child.wait(timeout=6),130)
                term.read(.2)
                self.assertIn(anim.SHOW.encode(),term.data)
                self.assertNotIn(b"Done",term.data)
                for pid in (leader,descendant):
                    try:
                        state=pathlib.Path(f"/proc/{pid}/stat").read_text().split(") ",1)[1][0]
                    except FileNotFoundError:
                        continue
                    self.assertEqual(state,"Z",pid)
        with Terminal(["preview","sleigh","--seconds","20"]) as term:
            term.waitfor(b"\x1b[?1049h")
            term.child.send_signal(signal.SIGTERM)
            self.assertEqual(term.child.wait(timeout=4),143)
            term.read(.2)
            self.assertIn(b"\x1b[?1049l",term.data)
            self.assertIn(anim.SHOW.encode(),term.data)

    def test_pty_dumb_terminal_and_no_color(self):
        with Terminal(["preview","hearts","--seconds",".1"],env=dict(ENV,TERM="dumb")) as term:
            self.assertEqual(term.child.wait(timeout=4),0)
            term.read(.2)
            self.assertIn(b"Preview: hearts",term.data)
            self.assertNotIn(b"\x1b",term.data)
        with Terminal(["preview","pulse","--seconds",".3"],env=dict(ENV,NO_COLOR="1")) as term:
            self.assertEqual(term.child.wait(timeout=4),0)
            term.read(.2)
            self.assertIn(anim.HIDE.encode(),term.data)
            self.assertIn(anim.SHOW.encode(),term.data)
            self.assertNotIn(b"\x1b[31m",term.data)

    def test_pty_progress_animates_reported_value(self):
        with Terminal(["progress","water","4"],stdin=subprocess.PIPE) as term:
            term.waitfor(b"  0%")
            term.child.stdin.write(b"2\n");term.child.stdin.flush()
            term.waitfor(b" 50%")
            first=len(term.data)
            term.read(.4)
            self.assertIn(b" 50%",term.data[first:])
            self.assertNotIn(b"100%",term.data)
            term.child.stdin.write(b"4\n");term.child.stdin.flush()
            term.child.stdin.close()
            self.assertEqual(term.child.wait(timeout=4),0)
            term.read(.2)
            self.assertIn(anim.SHOW.encode(),term.data)
            self.assertIn(b"Done",term.data)


if __name__ == "__main__":
    unittest.main()
