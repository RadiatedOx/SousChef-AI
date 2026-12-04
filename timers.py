import time
import threading
import winsound
from voice import speak


class TimerManager:
    def __init__(self):
        self.active_timers = []
        self._lock = threading.Lock()

    def add_timer(self, minutes, label="Cooking"):
        seconds = max(1, int(float(minutes) * 60))
        timer_obj = {"label": label.title(), "remaining": seconds, "active": True}
        with self._lock:
            self.active_timers.append(timer_obj)
        threading.Thread(target=self._run_timer, args=(timer_obj,), daemon=True).start()

    def cancel_timers(self):
        """Stops and clears active timers without ringing the alarm."""
        with self._lock:
            if not self.active_timers:
                return False
            for t in self.active_timers:
                t["active"] = False
            self.active_timers.clear()
            return True

    def _run_timer(self, timer_obj):
        while timer_obj["remaining"] > 0 and timer_obj["active"]:
            time.sleep(1)
            with self._lock:
                timer_obj["remaining"] -= 1

        # If canceled early, exit silently without ringing
        if not timer_obj["active"]:
            return

        with self._lock:
            if timer_obj in self.active_timers:
                self.active_timers.remove(timer_obj)

        for _ in range(3):
            winsound.Beep(1000, 400)
        speak(f"Timer alert! Your {timer_obj['label']} timer is done!")

    def get_display_text(self):
        with self._lock:
            if not self.active_timers:
                return "No active timers.\nSay: 'Set a 5 minute timer'"
            lines = []
            for t in self.active_timers:
                mins, secs = divmod(t["remaining"], 60)
                lines.append(f"⏱ {t['label']}: {mins:02d}:{secs:02d}")
            return "\n".join(lines)
