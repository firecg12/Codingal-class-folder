
import os, subprocess, sys, urllib.request, zipfile

PACKAGES = ["numpy", "sherpa-onnx", "soundfile", "sounddevice"]
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--disable-pip-version-check", *PACKAGES])

import numpy as np, sherpa_onnx, soundfile

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL_URL = {
    "dpdfnet": "https://codingal.s3.ap-south-1.amazonaws.com/media/blackops/lesson-plan-assets/M6_model_dpdfnet-a0f2.zip",
    "whisper-base-int8": "https://codingal.s3.ap-south-1.amazonaws.com/media/blackops/lesson-plan-assets/M6_model_whisper-base-int8-c7f5.zip"
}
MODELS = os.environ.get("M6_MODELS", os.path.join(HERE, "models"))
RATE, SECONDS = 16000, 5
FILE = sys.argv[sys.argv.index("--file") + 1] if "--file" in sys.argv else None
TEST = "--test" in sys.argv


def model(name):
    if not os.path.isdir(os.path.join(MODELS, name)):
        print("First run: downloading the %s model (only once)..." % name)
        os.makedirs(MODELS, exist_ok=True)
        zipfile.ZipFile(urllib.request.urlretrieve(MODEL_URL[name])[0]).extractall(MODELS)
    return os.path.join(MODELS, name)


denoiser = sherpa_onnx.OfflineSpeechDenoiserDpdfNetModelConfig(
    model=os.path.join(model("dpdfnet"), "dpdfnet2.onnx"),
    attenuation_limit_db=12.0
)

cleaner = sherpa_onnx.OfflineSpeechDenoiser(
    sherpa_onnx.OfflineSpeechDenoiserConfig(
        model=sherpa_onnx.OfflineSpeechDenoiserModelConfig(
            dpdfnet=denoiser,
            num_threads=max(1, (os.cpu_count() or 2) // 2)
        )
    )
)


# PART 1: AI noise removal
def clean(voice):
    result = cleaner.run(voice, RATE)
    return np.asarray(result.samples, dtype=np.float32)


# PART 2: Change playback speed
def speed(voice, factor):
    spots = np.arange(0, len(voice), factor)
    old_positions = np.arange(len(voice))
    result = np.interp(spots, old_positions, voice)
    return result.astype(np.float32)


# PART 3: Robot voice effect
def robot(voice):
    wave = np.sin(2 * np.pi * 50 * np.arange(len(voice)) / RATE)

    buzzy = voice * wave

    delay = int(0.03 * RATE)
    echo = np.concatenate((np.zeros(delay), buzzy))[:len(buzzy)]

    return (buzzy + 0.5 * echo).astype(np.float32)


def loud(voice):
    return (0.9 * voice / (np.abs(voice).max() or 1)).astype(np.float32)


def wiggles(voice):
    return int(np.sum(np.abs(np.diff(np.sign(voice))) > 0) / (len(voice) / RATE))


def turned_down(before, after):
    quiet = int(0.25 * RATE)
    return 20 * np.log10(
        np.sqrt(np.mean(before[:quiet] ** 2)) /
        max(np.sqrt(np.mean(after[:quiet] ** 2)), 1e-9)
    )


def make_voices(original):
    voices = {"original": original, "clean": clean(original)}

    voices.update(
        robot=robot(voices["clean"]),
        chipmunk=speed(voices["clean"], 1.5),
        giant=speed(voices["clean"], 0.75)
    )

    print("Noise turned down by %.1f dB (AI: DPDFNet2)" %
          turned_down(original, voices["clean"]))

    for name, voice in voices.items():
        print("%-9s: %.1f s, %5d wiggles a second  %s" %
              (
                  name,
                  len(voice) / RATE,
                  wiggles(voice),
                  "(AI)" if name == "clean" else "" if name == "original" else "(maths, not AI)"
              ))

        if name != "original":
            soundfile.write(
                os.path.join(HERE, "puppet_%s.wav" % name),
                loud(voice),
                RATE
            )

    return voices


if FILE:
    sound, rate = soundfile.read(FILE, dtype="float32", always_2d=True)

    voices = make_voices(
        np.interp(
            np.arange(0, len(sound), rate / RATE),
            np.arange(len(sound)),
            sound.mean(1)
        ).astype(np.float32)
    )

    if TEST:
        sys.exit()

import sounddevice

voices = voices if FILE else {}

while True:
    key = input("\n[r] record  [o] original  [c] AI clean  [1] robot  [2] chipmunk  [3] giant  [q] quit > ").strip().lower()

    if key == "q":
        break

    if key == "r":
        print("Recording for %d seconds... say your puppet line!" % SECONDS)

        recording = sounddevice.rec(
            SECONDS * RATE,
            samplerate=RATE,
            channels=1,
            dtype="float32"
        )

        sounddevice.wait()
        voices = make_voices(recording[:, 0])
        continue

    pick = {
        "o": "original",
        "c": "clean",
        "1": "robot",
        "2": "chipmunk",
        "3": "giant"
    }.get(key)

    if pick in voices:
        sounddevice.play(loud(voices[pick]), RATE)
        sounddevice.wait()
    elif pick:
        print("Press r to record first.")

print("Bye! Your puppet voices are saved next to this program.")
