
# ================================
# DEBATE WARM-UP COACH
# ================================

# ---------- SETUP (given to you) ----------
import os, subprocess, sys

PACKAGES = ["numpy", "sounddevice", "faster-whisper"]
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--disable-pip-version-check", *PACKAGES])

import random, urllib.request, zipfile
import numpy as np
from faster_whisper import WhisperModel, decode_audio

# ---------- SETTINGS (given) ----------
MODEL_ZIP = "https://codingal.s3.ap-south-1.amazonaws.com/media/blackops/lesson-plan-assets/M6_model_whisper-base-int8-c7f5.zip"
HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = os.path.join(HERE, "models", "whisper-base-int8")
RATE = 16000

TWISTERS = [
    "She sells seashells by the seashore.",
    "Peter Piper picked a peck of pickled peppers.",
    "How much wood would a woodchuck chuck if a woodchuck could chuck wood?",
    "Red lorry, yellow lorry.",
    "Six slippery snails slid slowly seaward.",
    "Fred fed Ted bread, and Ted fed Fred bread."
]

FILES = [
    a for a in sys.argv[sys.argv.index("--file") + 1:]
    if not a.startswith("--")
] if "--file" in sys.argv else []

# ---------- MODEL (given) ----------
if not os.path.isdir(MODEL):
    print("First run: downloading the Whisper model (64 MB). This happens only once...")
    urllib.request.urlretrieve(MODEL_ZIP, os.path.join(HERE, "model.zip"))

    with zipfile.ZipFile(os.path.join(HERE, "model.zip")) as pack:
        pack.extractall(os.path.join(HERE, "models"))

    os.remove(os.path.join(HERE, "model.zip"))

whisper = WhisperModel(
    MODEL,
    device="cpu",
    compute_type="int8",
    cpu_threads=max(1, (os.cpu_count() or 2) // 2)
)

# ---------- MICROPHONE (given) ----------
def record():
    import sounddevice

    chunks = []

    input("Press Enter, then say it as fast and as clearly as you can...")

    with sounddevice.InputStream(
        samplerate=RATE,
        channels=1,
        dtype="float32",
        callback=lambda data, *rest: chunks.append(data[:, 0].copy())
    ):
        input("Listening... press Enter when you finish.")

    return np.concatenate(chunks) if chunks else np.zeros(RATE, np.float32)


# ---------- PART 1: speech to text ----------
def listen(audio):
    segments, info = whisper.transcribe(
        audio,
        language="en",
        beam_size=1,
        vad_filter=True
    )

    text = " ".join(segment.text.strip() for segment in segments)

    return text


# ---------- PART 2: clean words ----------
def words(text):
    cleaned = "".join(
        ch.lower() if ch.isalpha() else " "
        for ch in text
    )

    return cleaned.split()


# ---------- PART 3: calculate score ----------
def score(target, heard):
    said = words(target)
    got = words(heard)

    got_joined = "".join(got)

    missed = [
        word for word in said
        if word not in got and word not in got_joined
    ]

    percentage = round((len(said) - len(missed)) / len(said) * 100)

    return percentage, missed


# ---------- ROUND SYSTEM (given) ----------
rounds = FILES or random.sample(TWISTERS, 3)

total = 0

print("DEBATE WARM-UP COACH: say each tongue twister. Whisper writes what it heard and scores how clear you were.")

for number, item in enumerate(rounds, 1):
    if FILES:
        audio = decode_audio(item, sampling_rate=RATE)
    else:
        print("\nRound %d:  >>> %s <<<" % (number, item))
        audio = record()

    heard = listen(audio)

    target = max(TWISTERS, key=lambda t: score(t, heard)[0]) if FILES else item

    percent, missed = score(target, heard)
    total += percent

    print("\nRound %d  Twister : %s\n         AI heard: %s  (%d words)" % (
        number, target, heard or "(nothing)", len(words(heard))
    ))

    print("         Score   : %d%%  %s" % (percent, "*" * (percent // 10)))

    print("         " + (
        "Tricky words: " + ", ".join(missed)
        if missed else "Every word was clear!"
    ))

print("\nWARM-UP SCORE: %d%% average over %d rounds" % (
    total / len(rounds), len(rounds)
))
