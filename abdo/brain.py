"""Gemini: sends the request + a screenshot, gets back steps. Based on Open Interface (GPL-3.0)."""
import io
import json
import os
import platform
from pathlib import Path

HERE = Path(__file__).resolve().parent


def installed_apps(limit=150):
    names = set()
    for var in ("ProgramData", "APPDATA"):
        base = os.environ.get(var)
        if base:
            for f in Path(base, "Microsoft", "Windows", "Start Menu").rglob("*.lnk"):
                if "uninstall" not in f.stem.lower():
                    names.add(f.stem)
    return sorted(names)[:limit]


def screenshot_jpeg():
    # Full size, so the coordinates the model returns match the real screen.
    import pyautogui
    buf = io.BytesIO()
    pyautogui.screenshot().convert("RGB").save(buf, format="JPEG", quality=70)
    return buf.getvalue()


def parse_reply(text):
    text = text or ""
    data = json.loads(text[text.find("{"): text.rfind("}") + 1])
    if not isinstance(data.get("steps", []), list):
        raise ValueError("steps is not a list")
    return {"steps": data.get("steps", []), "done": data.get("done")}


class Brain:
    def __init__(self, api_key, model):
        from google import genai
        import pyautogui
        self.client = genai.Client(api_key=api_key)
        self.model = model
        self.context = (HERE / "context.txt").read_text(encoding="utf-8")
        self.context += (f"\nInstalled apps: {', '.join(installed_apps())}."
                         f"\nOS: {platform.platform()}."
                         f"\nScreen size: {tuple(pyautogui.size())}.\n")

    def ask(self, request, step_num):
        from google.genai import types
        prompt = self.context + json.dumps(
            {"original_user_request": request, "step_num": step_num}, ensure_ascii=False)
        contents = [prompt, types.Part.from_bytes(data=screenshot_jpeg(), mime_type="image/jpeg")]
        config = types.GenerateContentConfig(response_mime_type="application/json")
        for attempt in (1, 2):
            reply = self.client.models.generate_content(model=self.model, contents=contents, config=config)
            try:
                return parse_reply(reply.text)
            except (ValueError, AttributeError):
                if attempt == 2:
                    raise ValueError("الرد من Gemini مش مفهوم، جرّب مرة ثانية")
