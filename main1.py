import eng_to_ipa as ipa
import pyttsx3
from pydub import AudioSegment
from PIL import Image
import cv2
import numpy as np
import os
import subprocess

# SETTINGS
TEXT = "Thiagarajar College in Madurai is a renowned institution known for academic excellence and holistic development. Established in 1949, it offers a wide range of undergraduate and postgraduate programs in arts, science, and commerce. The campus fosters innovation, discipline, and leadership among students, shaping them into future-ready professionals."
FPS = 10
FRAME_SIZE = (384, 384)
AUDIO_FILE = "speech.wav"
VIDEO_OUTPUT = "lip_sync.avi"
FINAL_OUTPUT = "lip_sync_final.mp4"
VISEME_IMG_DIR = "viseme_composites"
VISEME_COUNT = 22
EYES_CLOSED_IMG_PATH = "eyes_closed.png"

ipa_to_viseme = {
    '': 0, 'æ': 1, 'ə': 1, 'ʌ': 1, 'ɑ': 2, 'ɔ': 3, 'ɛ': 4, 'ʊ': 4, 'ɝ': 5,
    'j': 6, 'i': 6, 'ɪ': 6, 'w': 7, 'u': 7, 'o': 8, 'aʊ': 9, 'ɔɪ': 10, 'aɪ': 11,
    'h': 12, 'ɹ': 13, 'l': 14, 's': 15, 'z': 15, 'ʃ': 16, 'tʃ': 16, 'dʒ': 16, 'ʒ': 16,
    'ð': 17, 'f': 18, 'v': 18, 'd': 19, 't': 19, 'n': 19, 'θ': 19,
    'k': 20, 'g': 20, 'ŋ': 20, 'p': 21, 'b': 21, 'm': 21
}

def get_viseme_ids(text):
    ipa_phonemes = ipa.convert(text).replace('ˈ', '').replace('ˌ', '').split()
    visemes = []
    for ph in ipa_phonemes:
        if ph in ipa_to_viseme:
            visemes.append(ipa_to_viseme[ph])
        else:
            for ch in ph:
                visemes.append(ipa_to_viseme.get(ch, 0))
    return visemes

# Generate male voice using pyttsx3
engine = pyttsx3.init()
voices = engine.getProperty('voices')
for voice in voices:
    if "male" in voice.name.lower() or "david" in voice.name.lower():
        engine.setProperty('voice', voice.id)
        break
engine.save_to_file(TEXT, AUDIO_FILE)
engine.runAndWait()

# Get viseme sequence
viseme_seq = get_viseme_ids(TEXT)

# Estimate frame count
audio = AudioSegment.from_file(AUDIO_FILE, format="wav")
duration_sec = audio.duration_seconds
frame_count = int(duration_sec * FPS)
viseme_duration = duration_sec / len(viseme_seq)

# Load viseme images
viseme_images = {
    i: Image.open(os.path.join(VISEME_IMG_DIR, f"{i}.png")).convert("RGBA").resize(FRAME_SIZE)
    for i in range(VISEME_COUNT)
}
# Load eyes_closed image
eyes_closed_img = Image.open(EYES_CLOSED_IMG_PATH).convert("RGBA").resize(FRAME_SIZE)

# Create video
video = cv2.VideoWriter(VIDEO_OUTPUT, cv2.VideoWriter_fourcc(*'XVID'), FPS, FRAME_SIZE)

for i in range(frame_count):
    time_sec = i / FPS
    viseme_idx = min(int(time_sec / viseme_duration), len(viseme_seq) - 1)

    if (i + 1) % 32 == 0:  # Show eyes closed every 4th frame
        frame_img = eyes_closed_img
    else:
        viseme_id = viseme_seq[viseme_idx]
        frame_img = viseme_images.get(viseme_id, viseme_images[0])

    frame = cv2.cvtColor(np.array(frame_img), cv2.COLOR_RGBA2BGR)
    video.write(frame)

video.release()

# Run ffmpeg to merge audio and video
subprocess.run([
    "ffmpeg", "-y",
    "-i", VIDEO_OUTPUT,
    "-i", AUDIO_FILE,
    "-c:v", "copy",
    "-c:a", "aac",
    "-strict", "experimental",
    FINAL_OUTPUT
])
