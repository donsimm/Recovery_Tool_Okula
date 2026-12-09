"""Fortschritt von partclone: Sprache, Zahlenformat, Blockgrenzen, LC_ALL=C."""
from __future__ import annotations

import io
import sys
import unittest
from unittest import mock

from okula_recovery import imaging

DEUTSCH = (
    "Abgelaufen: 00:00:01, Verbleibend: 00:01:39, Abgeschlossen:   1,00%,   0,00byte/min,\r"
    "Current block:          0, Total block:    6291456, Complete:   0,00%\x1b[A\n"
    "Verstrichen: 00:00:02, Verbleibend: 00:00:00, Abgeschlossen: 100.00%, Rate:  96,64GB/min,\r"
    "Current block:    6291456, Total block:    6291456, Complete: 100.00%\n"
    "Gesamtzeit: 00:00:02, Ave. Rate:  96,64GB/min, 100.00% completed!\n").encode()
ENGLISCH = (
    "Elapsed: 00:00:01, Remaining: 00:01:39, Completed:  42.50%,   0.00byte/min,\r"
    "Current block:          0, Total block:    6291456, Complete:  42.50%\n").encode()


class _Chunks(io.RawIOBase):
    """Stream, der pro read1 genau einen vorgegebenen Block liefert."""

    def __init__(self, parts: list[bytes]):
        self.parts = list(parts)

    def read1(self, n: int = -1) -> bytes:
        return self.parts.pop(0) if self.parts else b""


def _run(parts: list[bytes]) -> imaging._Progress:
    p = imaging._Progress(_Chunks(parts))
    p.join()
    return p


class ProgressTest(unittest.TestCase):
    def test_german(self):
        self.assertEqual(_run([DEUTSCH]).pct, 100.0)

    def test_english(self):
        self.assertEqual(_run([ENGLISCH]).pct, 42.5)

    def test_decimal_comma(self):
        self.assertEqual(_run([b"Abgeschlossen:  12,34%\r"]).pct, 12.34)

    def test_block_line_ignored(self):
        # Blockzeile ("Complete:") steht nach der Zeitzeile und darf sie nicht überstimmen
        self.assertEqual(_run([DEUTSCH[:DEUTSCH.index(b"\n")]]).pct, 1.0)
        zeit = b"Elapsed: 1, Completed:  1.00%, Rate: 0\rCurrent block: 0, Total block: 9, Complete:   0.00%\n"
        self.assertEqual(_run([zeit]).pct, 1.0)

    def test_split_between_blocks(self):
        # Wert zerrissen: der Rest darf nie einen falschen Wert liefern
        p = _run([b"Completed:  10.00%\rElapsed: 5, Completed:  5", b"0.00%\r"])
        self.assertEqual(p.pct, 50.0)

    def test_split_never_partial(self):
        p = imaging._Progress(_Chunks([b"Abgeschlossen:   7"]))
        p.join()
        self.assertIsNone(p.pct)


class EnvTest(unittest.TestCase):
    def test_run_pipe_sets_lc_all(self):
        with mock.patch.dict("os.environ", {"LC_ALL": "de_CH.UTF-8", "FOO": "bar"}), \
                mock.patch("subprocess.Popen") as popen:
            imaging._run_pipe([[sys.executable, "-c", "pass"]])
        env = popen.call_args.kwargs["env"]
        self.assertEqual(env["LC_ALL"], "C")
        self.assertEqual(env["FOO"], "bar")

    def test_pipe_into_sets_lc_all(self):
        proc = mock.MagicMock()
        proc.wait.return_value = 0
        proc.returncode = 0
        proc.stderr = io.BytesIO(DEUTSCH)
        with mock.patch("subprocess.Popen", return_value=proc) as popen:
            try:
                imaging._pipe_into([[sys.executable, "-c", "pass"]], [b"x"], {})
            except Exception:
                pass  # nur die Umgebung beim Start interessiert
        self.assertEqual(popen.call_args.kwargs["env"]["LC_ALL"], "C")


if __name__ == "__main__":
    unittest.main()
