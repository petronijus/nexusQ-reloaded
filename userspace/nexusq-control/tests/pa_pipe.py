"""A stand-in for `pactl subscribe`'s stdout: pa_watch_thread reads the raw fd
(pa_event_batches), so a fake Popen hands it a real pipe holding the lines."""

import os


class PipeStdout:
    def __init__(self, lines=()):
        self._r, w = os.pipe()
        data = "".join(ln if ln.endswith("\n") else ln + "\n" for ln in lines)
        os.write(w, data.encode())
        os.close(w)  # the subscribe ends after these lines, like a PulseAudio restart

    def fileno(self):
        return self._r

    def close(self):
        try:
            os.close(self._r)
        except OSError:
            pass
