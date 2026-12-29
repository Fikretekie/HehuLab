"""💲 Dec 25 (Fik: "I need all Qwen"): the thumbnail words and the Short's sentences ask Qwen first, OpenAI is the back-up."""
import io
import json

import promo


class W:
    BUCKET = "b"
    switch = ""

    def _ssm(self, name):
        return "key"

    def sh(self, cmd):
        if not self.switch:
            raise RuntimeError("no file")
        return json.dumps({"ai": self.switch})

    def log(self, *a):
        pass

    def ai_paid(self, *a, **k):
        pass


def fake(monkeypatch, qwen, openai):
    asked = []

    def urlopen(req, timeout=0):
        who = "qwen" if "openrouter" in req.full_url else "openai"
        asked.append(who)
        said = qwen if who == "qwen" else openai
        return io.BytesIO(json.dumps({"choices": [{"message": {"content": said}}]}).encode())
    monkeypatch.setattr(promo.urllib.request, "urlopen", urlopen)
    return asked


LONG = "ታሪኽ ናይ ጋላባት ከተማ ካብ ጥንቲ ክሳብ ሎሚ ብሓጺሩ"


def test_qwen_first_then_openai(monkeypatch):
    asked = fake(monkeypatch, '{"words": "ታሪኽ ጋላባት"}', '{"words": "ጋላባት"}')
    assert promo.short_title(W(), LONG, {}) == "ታሪኽ ጋላባት" and asked == ["qwen"]
    asked = fake(monkeypatch, '{"words": "Gallabat history"}', '{"words": "ጋላባት"}')  # the wrong letters
    assert promo.short_title(W(), LONG, {}) == "ጋላባት" and asked == ["qwen", "openai"]
    w = W()
    w.switch = "openai"
    asked = fake(monkeypatch, "x", '{"words": "ጋላባት"}')
    assert promo.short_title(w, LONG, {}) == "ጋላባት" and asked == ["openai"]


def test_short_sentences(monkeypatch):
    lines = [{"a": 0, "b": 3, "text": "one"}, {"a": 3, "b": 6, "text": "two"}]
    asked = fake(monkeypatch, '{"pick": [2]}', "")
    assert promo.ask_ai(W(), lines, {}) == [1] and asked == ["qwen"]
    asked = fake(monkeypatch, "sorry", '{"pick": [1]}')
    assert promo.ask_ai(W(), lines, {}) == [0] and asked == ["qwen", "openai"]
