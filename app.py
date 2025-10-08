import os
import subprocess
import cv2
import numpy as np
from PIL import Image
import pyttsx3
from pydub import AudioSegment
import eng_to_ipa as ipa

from flask import Flask, render_template, request, send_file, url_for

app = Flask(__name__)

# -------------------- CONFIG --------------------
FPS = 10
FRAME_SIZE = (384, 384)
VISEME_IMG_DIR = "viseme_composites"
VISEME_COUNT = 22
EYES_CLOSED_IMG_PATH = "eyes_closed.png"
VIDEO_RAW = "lip_sync.avi"
FINAL_OUTPUT = os.path.join("static", "lip_sync_final.mp4")

# -------------------- MAPPING --------------------
ipa_to_viseme = {
    '': 0, 'æ': 1, 'ə': 1, 'ʌ': 1, 'ɑ': 2, 'ɔ': 3, 'ɛ': 4, 'ʊ': 4, 'ɝ': 5,
    'j': 6, 'i': 6, 'ɪ': 6, 'w': 7, 'u': 7, 'o': 8, 'aʊ': 9, 'ɔɪ': 10, 'aɪ': 11,
    'h': 12, 'ɹ': 13, 'l': 14, 's': 15, 'z': 15, 'ʃ': 16, 'tʃ': 16, 'dʒ': 16, 'ʒ': 16,
    'ð': 17, 'f': 18, 'v': 18, 'd': 19, 't': 19, 'n': 19, 'θ': 19,
    'k': 20, 'g': 20, 'ŋ': 20, 'p': 21, 'b': 21, 'm': 21
}


# -------------------- UTIL --------------------
def get_viseme_ids(text: str):
    ipa_phonemes = ipa.convert(text).replace('ˈ', '').replace('ˌ', '').split()
    visemes = []
    for ph in ipa_phonemes:
        if ph in ipa_to_viseme:
            visemes.append(ipa_to_viseme[ph])
        else:
            for ch in ph:
                visemes.append(ipa_to_viseme.get(ch, 0))
    return visemes


# -------------------- ROUTES --------------------
@app.route('/')
def index():
    return render_template('index.html')


@app.route('/generate', methods=['POST'])
def generate():
    TEXT = request.form['user_text']
    AUDIO_FILE = "speech.wav"

    # 1️⃣ Generate TTS audio
    engine = pyttsx3.init()
    voices = engine.getProperty('voices')
    for voice in voices:
        if "male" in voice.name.lower() or "david" in voice.name.lower():
            engine.setProperty('voice', voice.id)
            break
    engine.save_to_file(TEXT, AUDIO_FILE)
    engine.runAndWait()

    # 2️⃣ Generate viseme sequence
    viseme_seq = get_viseme_ids(TEXT)

    # 3️⃣ Load audio info
    audio = AudioSegment.from_file(AUDIO_FILE, format="wav")
    duration_sec = audio.duration_seconds
    frame_count = int(duration_sec * FPS)
    viseme_duration = duration_sec / len(viseme_seq)

    # 4️⃣ Load viseme + eye images
    viseme_images = {
        i: Image.open(os.path.join(VISEME_IMG_DIR, f"{i}.png")).convert("RGBA").resize(FRAME_SIZE)
        for i in range(VISEME_COUNT)
    }
    eyes_closed_img = Image.open(EYES_CLOSED_IMG_PATH).convert("RGBA").resize(FRAME_SIZE)

    # 5️⃣ Create video writer (MP4-compatible)
    video = cv2.VideoWriter(VIDEO_RAW, cv2.VideoWriter_fourcc(*'mp4v'), FPS, FRAME_SIZE)

    # 6️⃣ Generate frames
    for i in range(frame_count):
        time_sec = i / FPS
        viseme_idx = min(int(time_sec / viseme_duration), len(viseme_seq) - 1)
        if (i + 1) % 32 == 0:
            frame_img = eyes_closed_img
        else:
            viseme_id = viseme_seq[viseme_idx]
            frame_img = viseme_images.get(viseme_id, viseme_images[0])
        frame = cv2.cvtColor(np.array(frame_img), cv2.COLOR_RGBA2BGR)
        video.write(frame)

    video.release()

    # 7️⃣ Ensure /static folder
    os.makedirs('static', exist_ok=True)

    # 8️⃣ Merge audio + video (fully encode)
    subprocess.run([
        "ffmpeg", "-y",
        "-i", VIDEO_RAW,
        "-i", AUDIO_FILE,
        "-c:v", "libx264", "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        FINAL_OUTPUT
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    return render_template(
        "result.html",
        video_path=url_for('static', filename='lip_sync_final.mp4')
    )


@app.route('/download')
def download():
    return send_file(FINAL_OUTPUT, as_attachment=True)


@app.route('/favicon.ico')
def favicon():
    return '', 204


if __name__ == '__main__':
    app.run(debug=True)


# import os
# import subprocess
# import cv2
# import numpy as np
# from PIL import Image
# import pyttsx3
# from pydub import AudioSegment
# import eng_to_ipa as ipa

# from flask import Flask, render_template, request, send_file, url_for


# app = Flask(__name__)

# FPS = 10
# FRAME_SIZE = (384, 384)
# VISEME_IMG_DIR = "viseme_composites"
# VISEME_COUNT = 22
# EYES_CLOSED_IMG_PATH = "eyes_closed.png"
# VIDEO_OUTPUT = "lip_sync.avi"
# FINAL_OUTPUT = "static/lip_sync_final.mp4"  # Save in static folder for Flask serving


# ipa_to_viseme = {
#     '': 0, 'æ': 1, 'ə': 1, 'ʌ': 1, 'ɑ': 2, 'ɔ': 3, 'ɛ': 4, 'ʊ': 4, 'ɝ': 5,
#     'j': 6, 'i': 6, 'ɪ': 6, 'w': 7, 'u': 7, 'o': 8, 'aʊ': 9, 'ɔɪ': 10, 'aɪ': 11,
#     'h': 12, 'ɹ': 13, 'l': 14, 's': 15, 'z': 15, 'ʃ': 16, 'tʃ': 16, 'dʒ': 16, 'ʒ': 16,
#     'ð': 17, 'f': 18, 'v': 18, 'd': 19, 't': 19, 'n': 19, 'θ': 19,
#     'k': 20, 'g': 20, 'ŋ': 20, 'p': 21, 'b': 21, 'm': 21
# }

# def get_viseme_ids(text):
#     ipa_phonemes = ipa.convert(text).replace('ˈ', '').replace('ˌ', '').split()
#     visemes = []
#     for ph in ipa_phonemes:
#         if ph in ipa_to_viseme:
#             visemes.append(ipa_to_viseme[ph])
#         else:
#             for ch in ph:
#                 visemes.append(ipa_to_viseme.get(ch, 0))
#     return visemes

# @app.route('/')
# def index():
#     return render_template('index.html')

# @app.route('/generate', methods=['POST'])
# def generate():
#     TEXT = request.form['user_text']
#     AUDIO_FILE = "speech.wav"

#     # Generate TTS audio using pyttsx3
#     engine = pyttsx3.init()
#     voices = engine.getProperty('voices')
#     for voice in voices:
#         if "male" in voice.name.lower() or "david" in voice.name.lower():
#             engine.setProperty('voice', voice.id)
#             break
#     engine.save_to_file(TEXT, AUDIO_FILE)
#     engine.runAndWait()

#     # Get viseme sequence from text
#     viseme_seq = get_viseme_ids(TEXT)

#     # Load audio and get duration
#     audio = AudioSegment.from_file(AUDIO_FILE, format="wav")
#     duration_sec = audio.duration_seconds
#     frame_count = int(duration_sec * FPS)
#     viseme_duration = duration_sec / len(viseme_seq)

#     # Load viseme images and eyes closed image
#     viseme_images = {
#         i: Image.open(os.path.join(VISEME_IMG_DIR, f"{i}.png")).convert("RGBA").resize(FRAME_SIZE)
#         for i in range(VISEME_COUNT)
#     }
#     eyes_closed_img = Image.open(EYES_CLOSED_IMG_PATH).convert("RGBA").resize(FRAME_SIZE)

#     # Create video writer
#     video = cv2.VideoWriter(VIDEO_OUTPUT, cv2.VideoWriter_fourcc(*'XVID'), FPS, FRAME_SIZE)

#     # Generate frames with visemes and occasional eye blinks
#     for i in range(frame_count):
#         time_sec = i / FPS
#         viseme_idx = min(int(time_sec / viseme_duration), len(viseme_seq) - 1)
#         if (i + 1) % 32 == 0:  # eyes closed every 32 frames
#             frame_img = eyes_closed_img
#         else:
#             viseme_id = viseme_seq[viseme_idx]
#             frame_img = viseme_images.get(viseme_id, viseme_images[0])

#         frame = cv2.cvtColor(np.array(frame_img), cv2.COLOR_RGBA2BGR)
#         video.write(frame)

#     video.release()

#     # Ensure static directory exists
#     if not os.path.exists('static'):
#         os.makedirs('static')

#     # Merge audio and video using ffmpeg
#     subprocess.run([
#         "ffmpeg", "-y",
#         "-i", VIDEO_OUTPUT,
#         "-i", AUDIO_FILE,
#         "-c:v", "copy",
#         "-c:a", "aac",
#         "-strict", "experimental",
#         FINAL_OUTPUT
#     ])

#     return render_template("result.html", video_path=url_for('static', filename='lip_sync_final.mp4'))


# @app.route('/download')
# def download():
#     return send_file(FINAL_OUTPUT, as_attachment=True)

# if __name__ == '__main__':
#     app.run(debug=True)
