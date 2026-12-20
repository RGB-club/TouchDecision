"""One background request at a time. No TouchDesigner here."""

import queue
import threading


class Worker:
    """start() runs a function on a thread, poll() returns its outcome once.

    Every job has a ticket. After drop() the outcome of a running job is ignored.
    """

    def __init__(self):
        self._done = queue.Queue()
        self._ticket = 0
        self.busy = False

    def start(self, job):
        if self.busy:
            raise RuntimeError("a request is already running")
        self._ticket += 1
        self.busy = True
        threading.Thread(target=self._run, args=(self._ticket, job, self._done),
                         name="TouchDecision", daemon=True).start()

    @staticmethod
    def _run(ticket, job, done):
        try:
            done.put((ticket, job(), None))
        except BaseException as exc:
            done.put((ticket, None, exc))

    def poll(self):
        """(result, error) of the current job, or None."""
        while True:
            try:
                ticket, result, error = self._done.get_nowait()
            except queue.Empty:
                return None
            if self.busy and ticket == self._ticket:
                self.busy = False
                return result, error

    def drop(self):
        self._ticket += 1
        self.busy = False
