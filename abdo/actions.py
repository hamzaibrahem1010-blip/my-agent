"""Runs the steps on the computer. Based on Open Interface's interpreter (GPL-3.0)."""
import time

ALLOWED = {"click", "doubleClick", "rightClick", "tripleClick", "moveTo", "moveRel", "dragTo", "dragRel",
           "scroll", "hscroll", "mouseDown", "mouseUp", "write", "typewrite", "press", "hotkey",
           "keyDown", "keyUp", "sleep"}
DANGER_KEYS = {"delete", "del"}


def _keys(p):
    k = p.get("keys", p.get("key"))
    if k is None:
        k = list(p.values())
    return [k] if isinstance(k, str) else list(k)


def is_risky(step):
    """Flagged by the model, or a delete / close shortcut."""
    if step.get("risky"):
        return True
    name = str(step.get("function", "")).split(".")[-1]
    p = step.get("parameters") or {}
    if name in ("press", "hotkey", "keyDown"):
        keys = {str(k).lower() for k in _keys(p)}
        if keys & DANGER_KEYS or {"alt", "f4"} <= keys:
            return True
    return False


def run_step(step):
    import pyautogui
    name = str(step.get("function", "")).split(".")[-1]
    p = dict(step.get("parameters") or {})
    if name not in ALLOWED:
        raise ValueError(f"أمر غير مسموح: {name}")
    if name == "sleep":
        time.sleep(min(float(p.get("secs", p.get("seconds", 1))), 15))
    elif name in ("write", "typewrite"):
        text = str(p.get("string") or p.get("text") or p.get("message") or "")
        if text.isascii():
            pyautogui.write(text, interval=0.02)
        else:  # pyautogui cannot type Arabic, so paste it
            import pyperclip
            old = pyperclip.paste()
            pyperclip.copy(text)
            pyautogui.hotkey("ctrl", "v")
            time.sleep(0.25)
            pyperclip.copy(old)
    elif name == "press":
        pyautogui.press(_keys({k: v for k, v in p.items() if k in ("keys", "key")}),
                        presses=int(p.get("presses", 1)), interval=0.05)
    elif name == "hotkey":
        pyautogui.hotkey(*_keys(p))
    else:
        getattr(pyautogui, name)(**p)
