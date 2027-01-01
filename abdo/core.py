"""Request loop with stop, step limit and confirmation. Based on Open Interface (GPL-3.0)."""
import threading
import time

from actions import is_risky, run_step

MAX_ROUNDS = 20


class Core:
    def __init__(self, status, confirm, brain=None, runner=run_step):
        self.status, self.confirm, self.brain, self.runner = status, confirm, brain, runner
        self.job = 0
        self.lock = threading.Lock()

    def stop(self):
        with self.lock:
            self.job += 1

    def start(self, request):
        with self.lock:
            self.job += 1
            job = self.job
        threading.Thread(target=self.execute, args=(request, job), daemon=True).start()

    def execute(self, request, job):
        if not self.brain:
            self.status("حط مفتاح Gemini من الإعدادات")
            return "nokey"
        try:
            for round_num in range(MAX_ROUNDS):
                if job != self.job:
                    return "stopped"
                self.status("بفكر...")
                reply = self.brain.ask(request, round_num)
                for step in reply["steps"]:
                    if job != self.job:
                        return "stopped"
                    why = step.get("human_readable_justification") or step.get("function")
                    if is_risky(step) and not self.confirm(str(why)):
                        self.status("ما نفذتها")
                        return "refused"
                    if job != self.job:
                        return "stopped"
                    self.status(str(why))
                    self.runner(step)
                if reply["done"]:
                    self.status(str(reply["done"]))
                    return "done"
                if not reply["steps"]:
                    self.status("ما قدرت أعملها")
                    return "empty"
                time.sleep(0.3)
            self.status("وقفت: صار خطوات كثير")
            return "limit"
        except Exception as e:
            if type(e).__name__ == "FailSafeException":
                self.status("وقفت لأن الماوس صار بزاوية الشاشة")
                return "failsafe"
            self.status(f"صار خطأ: {e}")
            return "error"
