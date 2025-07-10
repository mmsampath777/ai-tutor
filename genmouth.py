import os
import cv2
from tkinter import filedialog, Tk
from PIL import Image

# === CONFIGURATION ===
viseme_dir = "visemes_png"         # Your pre-cropped mouth PNGs
output_dir = "viseme_composites"       # Where final composites are saved
os.makedirs(output_dir, exist_ok=True)

# === Step 1: Select Avatar and Choose Mouth Position ===
Tk().withdraw()
print("📂 Select the base avatar image:")
avatar_path = filedialog.askopenfilename(title="Select avatar", filetypes=[("Image files", "*.png *.jpg *.jpeg")])
if not avatar_path:
    print("❌ No avatar selected.")
    exit()

avatar_cv = cv2.imread(avatar_path)
avatar_pil = Image.fromarray(cv2.cvtColor(avatar_cv, cv2.COLOR_BGR2RGBA))

print("🖱 Select the mouth position on the avatar.")
x, y, w, h = cv2.selectROI("Mouth Position", avatar_cv)
cv2.destroyWindow("Mouth Position")

if (x, y, w, h) == (0, 0, 0, 0):
    print("❌ Invalid region selected.")
    exit()

print(f"✅ Mouth will be pasted at: ({x}, {y}) with size ({w}, {h})")

# === Step 2: Composite with Each Viseme ===
for i in range(22):
    viseme_path = os.path.join(viseme_dir, f"{i}.png")
    if not os.path.exists(viseme_path):
        print(f"⚠️ viseme_{i}.png not found, skipping...")
        continue

    # Load and resize viseme mouth
    mouth = Image.open(viseme_path).convert("RGBA").resize((w, h))

    # Composite it onto the avatar
    composite = avatar_pil.copy()
    composite.paste(mouth, (x, y), mouth)

    # Save result
    out_path = os.path.join(output_dir, f"{i}.png")
    composite.save(out_path)
    print(f"✅ Saved: {out_path}")

print("🎉 All composites saved to:", output_dir)
