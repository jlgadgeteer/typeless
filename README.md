# Typeless

Push-to-talk voice dictation for **Windows** and **macOS**. Press a hotkey, speak, release — and accurate text is typed into whatever app your cursor is in. A self-hosted alternative to Wispr Flow with no subscription.

```
hotkey down -> mic records -> speech-to-text -> cleanup -> text appears at your cursor
```

## Why

Wispr Flow costs ~$12/month. Typeless does the same core job for pennies (or free):

| Option | Accuracy | Speed | Cost (approx.) |
|---|---|---|---|
| **Groq** `whisper-large-v3` (default) | excellent | ~1s | **Free tier**; paid ~$0.11/hour of audio |
| OpenAI `gpt-4o-transcribe` | excellent | ~1–2s | ~$0.006/min (1 hr/month ≈ $0.36) |
| Local `faster-whisper` | very good | depends on hardware | $0, fully offline |
| Custom (any OpenAI-compatible server) | varies | varies | $0 if self-hosted |

Even heavy dictation (an hour of actual talking per month) costs well under a dollar on the cloud providers. Prices change — check the providers' pricing pages.

## Install

Requires Python 3.10+.

```bash
pip install git+https://github.com/jlgadgeteer/typeless
```

or from a clone:

```bash
git clone https://github.com/jlgadgeteer/typeless
cd typeless
pip install .
```

For fully offline transcription, add the local extra: `pip install ".[local]"`

## Quickstart (Windows)

1. Get a free API key at <https://console.groq.com/keys> (no credit card for the free tier).
2. Configure and verify:

   ```powershell
   typeless setup          # pick provider, paste key, choose hotkey
   typeless test           # records 4s, prints the transcript
   typeless                # starts the tray app
   ```

3. Click into any text field, tap **Ctrl+Shift+Space**, speak, tap it again. Your words appear.
4. Optional: `typeless autostart enable` to launch it at login.

Notes:
- Text is injected via paste (Ctrl+V), so it works in nearly every app. Your previous clipboard is restored automatically.
- Apps running as Administrator won't receive input from a non-elevated Typeless; run Typeless elevated if you need to dictate into them.

## Quickstart (macOS)

Same steps, plus grant permissions the first time (System Settings → Privacy & Security):

- **Microphone** — for recording
- **Accessibility** — so Typeless can paste/type into other apps
- **Input Monitoring** — so the global hotkey works

Grant them to whatever launches Typeless (Terminal, iTerm, or the Python binary), then restart that app. Injection uses Cmd+V on macOS.

## Usage

| Command | What it does |
|---|---|
| `typeless` | Start dictation (tray icon: grey idle, red recording, amber transcribing) |
| `typeless run --no-tray` | Same, console-only |
| `typeless setup` | Interactive configuration |
| `typeless test [seconds]` | Record and print a transcript — verifies mic + provider |
| `typeless devices` | List microphones (set with `typeless config set audio_device 2`) |
| `typeless transcribe file.wav` | Transcribe an audio file (debugging) |
| `typeless config` | Show config file path and contents |
| `typeless config set KEY VALUE` | Change one setting |
| `typeless autostart enable\|disable\|status` | Run at login |

### Hotkey styles

- **Toggle** (default): tap `ctrl+shift+space` to start, tap again to stop.
- **Push-to-talk**: hold a key while speaking, release to transcribe — closest to Wispr Flow:

  ```bash
  typeless config set hotkey ctrl_r        # right Ctrl only
  typeless config set hotkey_mode hold
  ```

Hotkeys are `+`-separated: modifiers (`ctrl`, `shift`, `alt`, `win`/`cmd`, sided variants like `ctrl_r`), F-keys (`f8`), letters, `space`, etc.

## Accuracy tuning

1. **Vocabulary** — names and jargon the model should know:

   ```bash
   typeless config set vocabulary '["Jimi", "PostHog", "Groq", "kubectl"]'
   ```

2. **Replacements** — fix words it still gets wrong:

   ```bash
   typeless config set replacements '{"post hog": "PostHog"}'
   ```

3. **Language** — if you dictate in one language, pin it: `typeless config set language en`

4. **AI cleanup** (optional, off by default) — a second, nearly-free LLM pass that removes filler words ("um", "you know") and applies self-corrections ("meet at 5 — no wait, 6" → "meet at 6"), which is most of Wispr Flow's magic:

   ```bash
   typeless config set cleanup true
   ```

   Uses Llama on Groq or gpt-4o-mini on OpenAI, matching your provider. If transcription is local but you still want cleanup: `typeless config set cleanup_provider groq`. On any failure it falls back to the raw transcript, so you never lose a dictation.

## Going fully local (free + private)

```bash
pip install "typeless[local]"
typeless config set provider local
```

The default local model is `large-v3-turbo` (~1.6 GB download on first run; good accuracy, usable on a modern CPU, fast on a GPU). Lighter options: `typeless config set model small` or `distil-large-v3` (English only). You can also point provider `custom` at any self-hosted OpenAI-compatible server (whisper.cpp server, speaches, LocalAI):

```bash
typeless config set provider custom
typeless config set base_url http://localhost:8000/v1
```

## Configuration reference

`typeless config` prints the file location (e.g. `%APPDATA%\typeless\config.json` on Windows, `~/Library/Application Support/typeless/config.json` on macOS).

| Key | Default | Notes |
|---|---|---|
| `provider` | `groq` | `groq`, `openai`, `local`, `custom` |
| `model` | provider default | e.g. `whisper-large-v3-turbo` for cheaper Groq calls |
| `api_key` | empty | falls back to `GROQ_API_KEY` / `OPENAI_API_KEY` / `TYPELESS_API_KEY` env vars |
| `base_url` | empty | only for `custom` |
| `language` | auto | ISO code like `en` |
| `prompt` | empty | free-text context given to the model |
| `vocabulary` | `[]` | terms to bias recognition toward |
| `replacements` | `{}` | post-transcription find/replace (word-boundary, case-insensitive) |
| `hotkey` / `hotkey_mode` | `ctrl+shift+space` / `toggle` | `hold` = push-to-talk |
| `injection` | `paste` | `type` types character-by-character instead |
| `restore_clipboard` | `true` | put your old clipboard back after pasting |
| `append_space` | `true` | trailing space so consecutive dictations flow |
| `cleanup` / `cleanup_provider` / `cleanup_model` | off | LLM cleanup pass |
| `sounds` | `true` | start/stop/error blips |
| `audio_device` | system default | index or name from `typeless devices` |
| `max_seconds` | `120` | recording auto-stops after this |
| `silence_peak` / `min_seconds` | `500` / `0.3` | skip near-silent or accidental taps |
| `local_device` / `local_compute_type` | `auto` / `default` | faster-whisper hardware options |

## Troubleshooting

- **Nothing is typed** — on macOS, re-check Accessibility permission. Some terminals/apps block synthetic paste; try `typeless config set injection type`.
- **Hotkey does nothing** — on macOS, grant Input Monitoring. Pick a combo no other app owns; F-keys and sided modifiers (`ctrl_r`) are the most reliable.
- **"no API key"** — run `typeless setup` or set the `GROQ_API_KEY` env var.
- **Wrong mic** — `typeless devices`, then `typeless config set audio_device <index>`.
- **Poor accuracy** — add `vocabulary`, pin `language`, use `whisper-large-v3` (not turbo), speak with the mic 15–30 cm away.

## Roadmap

- Streaming transcription (see partial text while speaking)
- Voice activity detection (auto-stop when you stop talking)
- Packaged installers (PyInstaller) so Python isn't required
- Per-app formatting profiles (email vs. chat vs. code comments)

## Development

```bash
pip install -e ".[dev]"
ruff check .
pytest
```

MIT licensed.
