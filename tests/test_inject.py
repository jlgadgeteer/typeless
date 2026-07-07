from typeless import inject as inject_mod
from typeless.inject import Injector


class FakeClipboard:
    def __init__(self, initial="old contents"):
        self.value = initial
        self.history = [initial]

    def paste(self):
        return self.value

    def copy(self, value):
        self.value = value
        self.history.append(value)


def make_injector(monkeypatch, clipboard, **kwargs):
    monkeypatch.setattr(inject_mod, "pyperclip", clipboard)
    inj = Injector(**kwargs)
    inj.PASTE_SETTLE = 0
    inj.RESTORE_DELAY = 0
    return inj


def test_paste_mode_copies_pastes_and_restores(monkeypatch):
    clip = FakeClipboard()
    inj = make_injector(monkeypatch, clip, mode="paste", restore_clipboard=True)
    sent = []
    inj._send_paste = lambda: sent.append(clip.value)
    inj.inject("hello world ")
    assert sent == ["hello world "]
    inj._restore_thread.join(timeout=2)
    assert clip.value == "old contents"
    assert "hello world " in clip.history


def test_paste_without_restore(monkeypatch):
    clip = FakeClipboard()
    inj = make_injector(monkeypatch, clip, mode="paste", restore_clipboard=False)
    inj._send_paste = lambda: None
    inj.inject("new text")
    assert inj._restore_thread is None
    assert clip.value == "new text"


def test_type_mode_uses_controller():
    typed = []

    class FakeController:
        def type(self, text):
            typed.append(text)

    inj = Injector(mode="type")
    inj._kb = FakeController()
    inj.inject("abc")
    assert typed == ["abc"]


def test_empty_text_is_noop(monkeypatch):
    clip = FakeClipboard()
    inj = make_injector(monkeypatch, clip, mode="paste")
    inj._send_paste = lambda: (_ for _ in ()).throw(AssertionError("should not paste"))
    inj.inject("")
    assert clip.value == "old contents"
