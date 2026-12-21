# keittiofilosofi

Aamujatkot / Keittiöfilosofi: a pipeline for a late-night Finnish AI radio host persona, Rane Rautio.

It has two parts:

1. `prompt_pipeline/rane_script.py` builds a Finnish puhekieli monologue prompt and can call an OpenAI-compatible chat endpoint. It converts numbers and clock times to Finnish words for TTS.
2. `audio_mixer/mixer.py` mixes a speech track over background music. The music is ducked with ffmpeg `sidechaincompress` while speech plays, and the result is loudness-normalized with `loudnorm`.

## Requirements

- Python 3.9 or newer
- ffmpeg and ffprobe on your PATH (for example `brew install ffmpeg` or `apt install ffmpeg`)
- No third-party Python packages are required

## Generate a script

Dry run, which needs no API key and prints the prompt:

```
python -m prompt_pipeline.rane_script --topic "yövuoro ja kahvin tuoksu" --dry-run
```

Live generation uses these environment variables:

- `RANE_LLM_API_KEY` (required for live generation)
- `RANE_LLM_BASE_URL` (optional, default `https://api.openai.com/v1`)
- `RANE_LLM_MODEL` (optional, default `gpt-4o-mini`)

```
export RANE_LLM_API_KEY=...
python -m prompt_pipeline.rane_script --topic "yövuoro ja kahvin tuoksu" --out script.txt
```

If the key is not set, the script prints the prompt and exits.

## Text to speech

This repository does not include a TTS engine. Feed `script.txt` to the TTS engine of your choice to produce `speech.wav`. The script output already has numbers and times spelled out in Finnish.

## Mix speech over music

```
python -m audio_mixer.mixer --speech speech.wav --music music.mp3 --out episode.wav
```

Optional flags: `--threshold`, `--ratio`, `--music-gain-db` (default -3), and `--target-lufs` (default -16).

The music loops with `-stream_loop -1` so it covers the full speech length. The output is cut to the speech length.

## Pipeline order

1. Generate `script.txt` with `rane_script.py`.
2. Synthesize `speech.wav` with your TTS engine.
3. Mix `speech.wav` with a music bed using `mixer.py` to produce `episode.wav`.

## Notes

- The mixer has not been run against real audio in this repository. Verify the output with a short test clip first.
- The Finnish number and time conversion is a safety net. Check the output of unusual numbers before sending it to TTS.
