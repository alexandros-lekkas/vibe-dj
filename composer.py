"""One stateless, subscription-only Codex edit. The browser owns the song."""

import json
import os
import subprocess
import tempfile
import threading
from pathlib import Path

from music import KITS, LIBRARY, PITCHES

BUSY = threading.Lock()


def environment():
    return {
        "HOME": str(Path.home()),
        "PATH": os.environ["PATH"],
        "CODEX_HOME": str(Path.home() / ".codex"),
        "LANG": "C.UTF-8",
    }


def connected():
    try:
        check = subprocess.run(
            ["codex", "login", "status"],
            env=environment(),
            check=False,
            capture_output=True,
            text=True,
            timeout=8,
        )
        return (
            check.returncode == 0
            and "logged in using chatgpt" in (check.stdout + check.stderr).lower()
        )
    except (OSError, subprocess.SubprocessError):
        return False


def compose(request):
    prompt = request["prompt"]
    song = request["song"]
    if (
        not isinstance(prompt, str)
        or not 1 <= len(prompt.strip()) <= 4000
        or not isinstance(song, dict)
    ):
        raise ValueError("Describe the music in 1–4000 characters.")
    if not connected():
        raise ValueError("Sign in to the local Codex CLI with ChatGPT.")
    if not BUSY.acquire(blocking=False):
        raise ValueError("A song edit is already running.")
    try:
        return run_edit(prompt, song)
    finally:
        BUSY.release()


def run_edit(prompt, song):
    context = f"""You are the composer inside a local music sequencer. Never use tools.
Return only one JSON object with a short summary and changes to the supplied song.
Format {{"summary":"...","bars":4,"bpm":120,"key":"B minor","genre":"House","tracks":{{"lane":[[start,length,pitch,velocity]]}},"gain":{{"lane":0.7}},"instruments":{{"lane":"Organ"}}}}.
Omit unchanged fields and unchanged lanes. Each included lane replaces all its notes. Empty array silences. All IDs lowercase letters and hyphens. Use 16 steps per 4/4 bar, zero-based integer starts, positive integer lengths, MIDI 0–127, velocity 0.01-1. Kick 36 clap 39 hats 42 closed or 46 open. Use only keys from {PITCHES} plus major/minor. Use genre from {list(KITS)}. New lanes require an instrument from {list(LIBRARY)}. For the six built-in lanes kick clap hats bass keys lead default instruments are automatic by genre. When changing key, transpose all pitched parts yourself. If bars increase the app repeats unchanged parts. Make changes musical and idiomatic. For a blank song, compose a coherent loop unless only specific layers are requested. No commentary outside JSON.
Current score: {json.dumps(song, separators=(",", ":"))}
User direction: {prompt}"""
    with tempfile.TemporaryDirectory(prefix="vibe-codex-") as tmp:
        result = subprocess.run(
            [
                "codex",
                "exec",
                "--ignore-user-config",
                "--ignore-rules",
                "--ephemeral",
                "--skip-git-repo-check",
                "--sandbox",
                "read-only",
                "--disable",
                "shell_tool",
                "--disable",
                "unified_exec",
                "--disable",
                "multi_agent",
                "-c",
                "project_doc_max_bytes=0",
                "-c",
                'web_search="disabled"',
                "-c",
                'forced_login_method="chatgpt"',
                "-c",
                'model_reasoning_effort="low"',
                "--color",
                "never",
                "-",
            ],
            input=context,
            text=True,
            check=False,
            capture_output=True,
            cwd=tmp,
            env=environment(),
            timeout=120,
        )
    if result.returncode:
        raise ValueError(
            "Codex could not complete the edit. Check your ChatGPT sign-in and usage."
        )
    return json.loads(result.stdout.strip().removeprefix("```json").removesuffix("```"))
