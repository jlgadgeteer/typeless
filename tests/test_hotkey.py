import pytest

from typeless.hotkey import HotkeyListener, key_names, parse_hotkey


class K:
    """Stand-in for a pynput key event."""

    def __init__(self, name=None, char=None, vk=None):
        self.name = name
        self.char = char
        self.vk = vk


def test_parse_hotkey_aliases_and_spacing():
    assert parse_hotkey("Ctrl + Shift + Space") == frozenset({"ctrl", "shift", "space"})
    assert parse_hotkey("win+option+esc") == frozenset({"cmd", "alt", "escape"})
    assert parse_hotkey("ctrl_r") == frozenset({"ctrl_r"})


def test_parse_hotkey_invalid():
    with pytest.raises(ValueError):
        parse_hotkey("  +  ")


def test_key_names_sided_modifiers():
    assert key_names(K(name="ctrl_l")) == {"ctrl_l", "ctrl"}
    assert key_names(K(name="space")) == {"space"}


def test_key_names_control_char_and_vk_fallback():
    assert "v" in key_names(K(char="\x16"))
    assert key_names(K(vk=0x41)) == {"a"}
    assert key_names(K(char="A")) == {"a"}


def make_listener(mode, events):
    return HotkeyListener(
        "ctrl+shift+space",
        mode,
        on_activate=lambda: events.append("on"),
        on_deactivate=lambda: events.append("off"),
    )


def test_toggle_fires_once_per_full_press():
    events = []
    lst = make_listener("toggle", events)
    lst.handle_press(K(name="ctrl_l"))
    lst.handle_press(K(name="shift"))
    lst.handle_press(K(name="space"))
    assert events == ["on"]
    lst.handle_press(K(name="space"))  # OS key repeat must not re-trigger
    assert events == ["on"]
    lst.handle_release(K(name="space"))
    lst.handle_press(K(name="space"))
    assert events == ["on", "on"]


def test_hold_mode_activate_and_deactivate():
    events = []
    lst = make_listener("hold", events)
    for key in ("ctrl_l", "shift", "space"):
        lst.handle_press(K(name=key))
    assert events == ["on"]
    lst.handle_release(K(name="ctrl_l"))
    assert events == ["on", "off"]
    lst.handle_release(K(name="space"))
    assert events == ["on", "off"]


def test_hold_single_key():
    events = []
    lst = HotkeyListener(
        "f8", "hold", on_activate=lambda: events.append("on"),
        on_deactivate=lambda: events.append("off"),
    )
    lst.handle_press(K(name="f8"))
    lst.handle_release(K(name="f8"))
    assert events == ["on", "off"]
