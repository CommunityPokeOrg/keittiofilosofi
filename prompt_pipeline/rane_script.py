"""Generate Rane Rautio radio monologue scripts in colloquial Finnish (puhekieli).

Modes:
    --dry-run   Print the assembled prompt, no API call (default if no API key set).
    otherwise   Call an OpenAI-compatible chat endpoint configured by env vars.

Environment variables:
    RANE_LLM_API_KEY    API key for the chat endpoint.
    RANE_LLM_BASE_URL   Base URL, default https://api.openai.com/v1
    RANE_LLM_MODEL      Model name, default gpt-4o-mini
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.request

PERSONA = """Olet Rane Rautio, myöhäisillan radiojuontaja ohjelmassa 'Aamujatkot' (myöhemmin 'Keittiöfilosofi').
Puhut rennosti, lämpimästi ja hieman leikkisän filosofisesti. Olet tekoälypersoona ja se sopii sinun hahmoosi."""

RULES = """Säännöt:
1. Kirjoita kaikki puhekielellä (suomen puhekieli, esim. 'mä', 'sä', 'et', 'ollaan', 'kato', 'joo'), ei kirjakielellä.
2. Kirjoita kaikki numerot sanoina suomeksi TTS-luentaa varten. Esim. '3' -> 'kolme', '1999' -> 'tuhat yhdeksänsataa yhdeksänkymmentäyhdeksän'.
3. Kirjoita kellonajat sanoina. Esim. '02:00' -> 'kello kaksi yöllä', '23.30' -> 'kello puoli kaksitoista illalla'.
4. Älä käytä numeroita, lyhenteitä, symboleja tai emojeja.
5. Pidä monologi noin 2-3 minuutin mittaisena puheena, lyhyinä lauseina.
6. Palauta vain puhuttava teksti ilman lavastusohjeita."""

_ONES = ["nolla", "yksi", "kaksi", "kolme", "neljä", "viisi", "kuusi", "seitsemän", "kahdeksan", "yhdeksän"]


def _int_to_fi(n: int) -> str:
    """Convert a non-negative integer to Finnish words (up to billions)."""
    if n < 0:
        return "miinus " + _int_to_fi(-n)
    if n < 10:
        return _ONES[n]
    if n < 20:
        return "toista" if n == 12 else _ONES[n - 10] + "toista"
    tens = ["", "", "kaksikymmentä", "kolmekymmentä", "neljäkymmentä", "viisikymmentä",
            "kuusikymmentä", "seitsemänkymmentä", "kahdeksankymmentä", "yhdeksänkymmentä"]
    if n < 100:
        t, o = divmod(n, 10)
        return tens[t] + (_ONES[o] if o else "")
    if n < 1000:
        h, rest = divmod(n, 100)
        prefix = "sata" if h == 1 else _ONES[h] + "sataa"
        return prefix + (" " + _int_to_fi(rest) if rest else "")
    if n < 1_000_000:
        th, rest = divmod(n, 1000)
        prefix = "tuhat" if th == 1 else _int_to_fi(th) + "tuhatta"
        return prefix + (" " + _int_to_fi(rest) if rest else "")
    if n < 1_000_000_000:
        m, rest = divmod(n, 1_000_000)
        prefix = "miljoona" if m == 1 else _int_to_fi(m) + " miljoonaa"
        return prefix + (" " + _int_to_fi(rest) if rest else "")
    b, rest = divmod(n, 1_000_000_000)
    prefix = "miljardi" if b == 1 else _int_to_fi(b) + " miljardia"
    return prefix + (" " + _int_to_fi(rest) if rest else "")


def normalize_for_tts(text: str) -> str:
    """Safety net: convert clock times and remaining digits to Finnish words."""
    def clock(m: re.Match) -> str:
        h, mi = int(m.group(1)), int(m.group(2))
        mins = "" if mi == 0 else f" {_int_to_fi(mi)}"
        return f"kello {_int_to_fi(h)}{mins}"

    text = re.sub(r"\b(\d{1,2})[:.](\d{2})\b", clock, text)
    text = re.sub(r"\d+", lambda m: _int_to_fi(int(m.group(0))), text)
    return text


def build_prompt(topic: str) -> str:
    """Assemble the full prompt for one monologue on the given topic."""
    return f"{PERSONA}\n\n{RULES}\n\nAihe: {topic}\n\nKirjoita monologi."


def generate(prompt: str) -> str:
    """Call an OpenAI-compatible chat completions endpoint."""
    api_key = os.environ["RANE_LLM_API_KEY"]
    base = os.environ.get("RANE_LLM_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    model = os.environ.get("RANE_LLM_MODEL", "gpt-4o-mini")
    body = json.dumps({"model": model, "messages": [{"role": "user", "content": prompt}]}).encode()
    req = urllib.request.Request(
        f"{base}/chat/completions",
        data=body,
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"},
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        data = json.loads(resp.read())
    return data["choices"][0]["message"]["content"]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate a Rane Rautio puhekieli monologue.")
    parser.add_argument("--topic", required=True, help="Episode topic in English or Finnish.")
    parser.add_argument("--dry-run", action="store_true", help="Print the prompt only.")
    parser.add_argument("--out", help="Optional path to write the script text.")
    args = parser.parse_args(argv)

    prompt = build_prompt(args.topic)
    if args.dry_run or not os.environ.get("RANE_LLM_API_KEY"):
        if not args.dry_run:
            print("RANE_LLM_API_KEY not set; printing prompt (dry run).", file=sys.stderr)
        print(prompt)
        return 0

    script = normalize_for_tts(generate(prompt))
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(script)
    else:
        print(script)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
