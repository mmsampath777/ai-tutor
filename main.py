import eng_to_ipa as ipa
from gtts import gTTS
from pydub import AudioSegment
from PIL import Image
import cv2
import numpy as np
import os

# SETTINGS
TEXT = "Many powerful innovations have emerged from artificial intelligence.From facial recognition to voice-activated assistants, the range of applications is astonishingIn bustling cities, autonomous vehicles navigate complex traffic patterns using real-time data and deep learning.Meanwhile, in rural areas, AI is helping farmers monitor crop health with drones and satellite imagery. Despite these advancements, ethical questions arise—how do we ensure fairness, privacy, and transparency?Only time will tell how far this technology will shape the future of humanity."
FPS = 10
FRAME_SIZE = (384, 384)
AUDIO_FILE = "speech.mp3"
VIDEO_OUTPUT = "lip_sync.avi"
FINAL_OUTPUT = "lip_sync_final.mp4"
VISEME_IMG_DIR = "viseme_composites"
VISEME_COUNT = 22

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

# Generate audio
tts = gTTS(TEXT)
tts.save(AUDIO_FILE)

# Get viseme sequence
viseme_seq = get_viseme_ids(TEXT)

# Estimate frame count
# Estimate frame count
audio = AudioSegment.from_file(AUDIO_FILE, format="mp3")  # ✅ Use this instead of from_mp3
duration_sec = audio.duration_seconds
frame_count = int(duration_sec * FPS)
viseme_duration = duration_sec / len(viseme_seq)


# Load viseme images
viseme_images = {
    i: Image.open(os.path.join(VISEME_IMG_DIR, f"{i}.png")).convert("RGBA").resize(FRAME_SIZE)
    for i in range(VISEME_COUNT)
}

# Create video
video = cv2.VideoWriter(VIDEO_OUTPUT, cv2.VideoWriter_fourcc(*'XVID'), FPS, FRAME_SIZE)

for i in range(frame_count):
    time_sec = i / FPS
    viseme_idx = min(int(time_sec / viseme_duration), len(viseme_seq) - 1)
    viseme_id = viseme_seq[viseme_idx]
    frame_img = viseme_images.get(viseme_id, viseme_images[0])
    frame = cv2.cvtColor(np.array(frame_img), cv2.COLOR_RGBA2BGR)
    video.write(frame)

video.release()

import subprocess

# Run ffmpeg to merge audio and video
subprocess.run([
    "ffmpeg", "-y",  # overwrite output if it exists
    "-i", VIDEO_OUTPUT,
    "-i", AUDIO_FILE,
    "-c:v", "copy",
    "-c:a", "aac",
    "-strict", "experimental",
    FINAL_OUTPUT
])


