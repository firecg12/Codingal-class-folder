
# 10-Second Challenge: STARTER (Codingal AI Expert, Module 6 Lesson 2 assignment)
# Lines marked (given) are done for you. Your job is PART 1 to PART 3. Do them in order and run with --test after each.
# Stop: press q in the window (or close it). Errors appear in this terminal.
# Put this file in your Smart Recorder folder, next to test_shoutout.wav (the model is already in models/ after class).
# Run: python ten_second_challenge.py  (microphone)  or  python ten_second_challenge.py --file test_shoutout.wav  (add --test: no window)

import os, subprocess, sys

# (given) A. Installs and loads the packages, and downloads the model if it is not there yet (the same as Smart Recorder).
PACKAGES = ["numpy", "onnxruntime", "opencv-python", "soundfile", "sounddevice"]
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--disable-pip-version-check", *PACKAGES])

import queue, threading, time, urllib.request, zipfile
import cv2, numpy as np, onnxruntime, soundfile

MODEL_URL = "https://codingal.s3.ap-south-1.amazonaws.com/media/blackops/lesson-plan-assets/M6_model_silero_vad-3183.zip"
HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = os.path.join(HERE, "models", "silero_vad", "silero_vad.onnx")

if not os.path.exists(MODEL):
    zipfile.ZipFile(urllib.request.urlretrieve(MODEL_URL)[0]).extractall(os.path.join(HERE, "models"))

# (given) B. Settings
RATE, FRAME, START, STOP, HOLD, GOAL, DEAD_AIR = 16000, 512, 0.5, 0.35, 6, 10.0, 2.0

FILE = sys.argv[sys.argv.index("--file") + 1] if "--file" in sys.argv else None
TEST = "--test" in sys.argv

vad = onnxruntime.InferenceSession(MODEL)

state = {
    "memory": np.zeros((2, 1, 128), np.float32),
    "before": np.zeros(64, np.float32),
    "speaking": False,
    "hold": 0,
    "frames": 0,
    "on": TEST,
    "speech": 0.0,
    "clock": 0.0,
    "quiet": 0.0,
    "longest": 0.0,
    "result": "",
    "running": True
}

# (given) C. Sound and speech detection
def sounds(path):
    if path:
        audio, rate = soundfile.read(path, dtype="float32", always_2d=True)
        audio = np.interp(
            np.arange(0, len(audio), rate / RATE),
            np.arange(len(audio)),
            audio.mean(1)
        ).astype(np.float32)

        for i in range(0, len(audio) - FRAME + 1, FRAME):
            yield audio[i:i + FRAME]
            time.sleep(0 if TEST else FRAME / RATE)
        return

    import sounddevice

    heard = queue.Queue()

    with sounddevice.InputStream(
        samplerate=RATE,
        channels=1,
        blocksize=FRAME,
        callback=lambda data, *rest: heard.put(data[:, 0].copy())
    ):
        while state["running"]:
            yield heard.get()


def speech_chance(frame):
    x = np.concatenate([state["before"], frame])[None]
    state["before"] = frame[-64:]

    chance, state["memory"] = vad.run(
        None,
        {
            "input": x,
            "state": state["memory"],
            "sr": np.array(RATE, np.int64)
        }
    )

    return float(chance[0][0])


def decide(chance, was_speaking):
    voice = chance > START or (was_speaking and chance > STOP)
    state["hold"] = HOLD if voice else state["hold"] - 1
    return state["hold"] > 0


# ---------- PART 1: count speech and clock ----------
def count(speaking):
    frame_time = FRAME / RATE

    state["clock"] += frame_time

    if speaking:
        state["speech"] += frame_time


# ---------- PART 2: track silent gaps ----------
def track_pause(speaking):
    frame_time = FRAME / RATE

    if speaking:
        state["longest"] = max(state["longest"], state["quiet"])
        state["quiet"] = 0.0

    elif state["speech"] > 0:
        state["quiet"] += frame_time


# ---------- PART 3: calculate the result ----------
def result():
    off = abs(state["speech"] - GOAL)

    if off <= 0.5:
        stars = 3
    elif off <= 1.5:
        stars = 2
    elif off <= 3:
        stars = 1
    else:
        stars = 0

    if stars == 0:
        return f"Off by {off:.1f} s: try again!"

    return f"Off by {off:.1f} s: {'*' * stars}"


# (given) D. Background listening
def listen():
    try:
        for frame in sounds(FILE):
            was_speaking = state["speaking"]
            state["speaking"] = decide(speech_chance(frame), was_speaking)
            state["frames"] += 1

            if TEST and state["speaking"] != was_speaking:
                print("%5.1f s  voice %s" % (
                    state["frames"] * FRAME / RATE,
                    "starts" if state["speaking"] else "stops"
                ))

            if state["on"]:
                count(state["speaking"])
                track_pause(state["speaking"])

    finally:
        state["running"] = False


def report():
    return "Speech %.1f s   clock %.1f s   longest pause %.1f s (radio limit %.1f s)\n%s" % (
        state["speech"],
        state["clock"],
        state["longest"],
        DEAD_AIR,
        result()
    )


# (given) E. Test mode or interactive window
if TEST:
    listen()
    sys.exit(print(report()))

threading.Thread(target=listen, daemon=True).start()

FONT, WHITE, YELLOW = cv2.FONT_HERSHEY_SIMPLEX, (255, 255, 255), (0, 255, 255)

while state["running"]:
    view = np.full((360, 760, 3), 30, np.uint8)

    cv2.putText(
        view,
        "10-Second Challenge: a radio shout-out of exactly 10 s of real speech",
        (20, 40), FONT, 0.65, YELLOW, 2
    )

    cv2.putText(
        view,
        "SPACE start/stop   q quit   (pauses do not count!)",
        (20, 75), FONT, 0.5, WHITE, 1
    )

    cv2.circle(
        view,
        (60, 160),
        35,
        (60, 200, 60) if state["on"] and state["speaking"] else (90, 90, 90),
        -1
    )

    cv2.putText(
        view,
        "Timer hidden... stop at 10 s of speech!" if state["on"] else "Press SPACE, then talk",
        (120, 172), FONT, 1.0, WHITE, 2
    )

    for i, text in enumerate(state["result"].split("\n")):
        cv2.putText(view, text, (20, 260 + 35 * i), FONT, 0.6, YELLOW, 2)

    cv2.imshow("10-Second Challenge", view)
    key = cv2.waitKey(33) & 255

    if key in (ord("q"), 27) or cv2.getWindowProperty("10-Second Challenge", cv2.WND_PROP_VISIBLE) < 1:
        break

    if key == ord(" ") and state["on"]:
        state["on"], state["result"] = False, report()

    elif key == ord(" "):
        state.update(
            on=True,
            speech=0.0,
            clock=0.0,
            quiet=0.0,
            longest=0.0,
            result=""
        )

state["running"] = False
cv2.destroyAllWindows()
