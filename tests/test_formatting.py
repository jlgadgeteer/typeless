from typeless.formatting import build_prompt, format_text


def test_strips_and_appends_space():
    assert format_text("  hello world  ") == "hello world "
    assert format_text("hello", append_space=False) == "hello"


def test_empty_input():
    assert format_text("") == ""
    assert format_text("   ") == ""
    assert format_text(None) == ""


def test_replacements_word_boundary_case_insensitive():
    out = format_text(
        "jimmy said Jimmy's laptop is at jimmytown",
        replacements={"jimmy": "Jimi"},
        append_space=False,
    )
    assert out == "Jimi said Jimi's laptop is at jimmytown"


def test_build_prompt():
    assert build_prompt() == ""
    assert build_prompt("Software engineering context.") == "Software engineering context."
    assert build_prompt(vocabulary=["Groq", "pynput"]) == "Vocabulary: Groq, pynput."
    assert (
        build_prompt("Emails.", ["Jimi"]) == "Emails. Vocabulary: Jimi."
    )
