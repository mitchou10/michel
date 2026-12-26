import sys
import threading
import time

import pytest

from michel.platforms.program import Program, seconds

READ = (
    "import os, sys; "
    "sys.exit(sys.stdin.buffer.read() == b'abc' and len(os.environ['MICHEL_ASK']))"
)


def test_a_program_receives_the_text_and_gives_its_code():
    with Program() as program:
        assert program.run([sys.executable, "-c", READ], b"abc", "été") == 3


def test_it_stops_at_once():
    program = Program()
    threading.Timer(0.5, program.stop).start()
    start = time.monotonic()
    line = [sys.executable, "-c", "import time; time.sleep(30)"]
    assert program.run(line, b"x") == 0
    assert time.monotonic() - start < 10


def test_stopped_before_it_starts():
    program = Program()
    program.stop()
    assert program.run(["programme-absent"]) == 0


def test_a_missing_program_is_an_error():
    with pytest.raises(OSError):
        Program().run(["programme-absent"])


def test_length_of_a_sound(silence):
    assert seconds(silence(0.5)) == pytest.approx(0.5)
    for wrong in (b"", b"RIFF", b"ID3 un mp3"):
        with pytest.raises(OSError, match="jouer"):
            seconds(wrong)
