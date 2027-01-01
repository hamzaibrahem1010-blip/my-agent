"""Wake word "يا عبده" using the SpeechRecognition package (audio goes to Google)."""
import re
import threading

WAKE = re.compile(r"(?:يا\s*)?عبد[وهة](?![\w])")
STOP = re.compile(r"^(?:وقف|بس|ستوب|توقف|خلص)$")


def split_wake(text):
    """None if not called, else the command said after the name (may be empty)."""
    m = WAKE.search(text or "")
    return None if not m else text[m.end():].strip(" ،,.!؟")


class Listener:
    def __init__(self, on_command, on_stop, status):
        self.on_command, self.on_stop, self.status = on_command, on_stop, status
        self.running = False
        self.thread = None

    def toggle(self):
        if self.running:
            self.running = False
        elif not (self.thread and self.thread.is_alive()):
            self.running = True
            self.thread = threading.Thread(target=self._loop, daemon=True)
            self.thread.start()
        return self.running

    def handle(self, text, awaiting):
        """Returns True if the next sentence is the command."""
        rest = split_wake(text)
        if rest is None:
            if not awaiting:
                return False
            rest = text.strip()
        if STOP.match(rest):
            self.on_stop()
        elif rest:
            self.on_command(rest)
        else:
            self.status("نعم؟ احكي طلبك")
            self.beep()
            return True
        return False

    def beep(self):
        try:
            import winsound
            winsound.Beep(900, 150)
        except Exception:
            pass

    def _loop(self):
        try:
            import speech_recognition as sr
            rec = sr.Recognizer()
            rec.pause_threshold = 0.7
            awaiting = False
            with sr.Microphone() as source:
                rec.adjust_for_ambient_noise(source, duration=0.5)
                self.status('سامعك.. احكي "يا عبده"')
                while self.running:
                    try:
                        audio = rec.listen(source, timeout=3, phrase_time_limit=12)
                        text = rec.recognize_google(audio, language="ar-JO")
                    except (sr.WaitTimeoutError, sr.UnknownValueError):
                        continue
                    if self.running:
                        awaiting = self.handle(text, awaiting)
        except Exception as e:
            self.running = False
            self.status(f"المايك مش شغال: {e}")
