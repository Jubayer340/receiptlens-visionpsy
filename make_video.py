"""Build the <=2 minute captioned demo video (no voice required by rules).

Slides are rendered with PIL, then ffmpeg stitches them into demo.mp4.
Captions state plainly when an answer is a demo answer vs a model answer;
pass --model after a real VisionPsy2 run to change the caption wording.
"""
import argparse
import os
import subprocess
import textwrap

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 1280, 720
FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
BG, FG, MUTED, ACCENT = (14, 22, 38), (238, 242, 248), (159, 179, 204), (47, 125, 225)


def slide(title, lines, image=None):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 10], fill=ACCENT)
    d.text((60, 50), title, font=ImageFont.truetype(FB, 46), fill=FG)
    y = 140
    for line in lines:
        for part in textwrap.wrap(line, 46 if image else 62):
            d.text((60, y), part, font=ImageFont.truetype(FS, 30), fill=MUTED)
            y += 42
        y += 14
    if image:
        pic = Image.open(os.path.join(HERE, "samples", image)).convert("RGB")
        pic.thumbnail((430, 520))
        img.paste(pic, (W - pic.width - 60, 130))
    return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", action="store_true",
                    help="caption answers as real VisionPsy2 output")
    args = ap.parse_args()
    src = "VisionPsy2 answer" if args.model else "Demo answer (labelled in app)"
    slides = [
        slide("ReceiptLens", [
            "An everyday photo helper powered by QVAC VisionPsy2.",
            "Photograph a receipt, medicine label or sign.",
            "The model reads it locally. The photo never leaves the device.",
            "Track: Everyday apps."]),
        slide("1. Clear receipt", [
            f"{src}: Rahim General Store, 12 Jan 2027.",
            "5 items read: rice 420, oil 185, eggs 150, milk 90, sugar 115.",
            "App check: items add up to 960. Total matches.",
            "Result is structured JSON, ready to save."],
            "receipt_clear.png"),
        slide("2. Medicine label", [
            f"{src}: ParaCare 500 mg.",
            "Dosage: 1 tablet every 6 hours.",
            "Maximum: 8 tablets in 24 hours. Expiry 08/2028.",
            "Warning kept visible: keep away from children.",
            "An aid only, never medical advice."],
            "medicine_label.png"),
        slide("3. Tricky case: blurry receipt", [
            "Prices are covered by a stain. The photo is blurry.",
            "The prompt says: do not guess digits.",
            "Unclear fields are flagged for human verification",
            "instead of inventing numbers.",
            "The blurry total is marked verify before saving."],
            "receipt_blurry.png"),
        slide("Human correction stays in control", [
            "Original answer is shown beside the structured result.",
            "Edit any field, then save to history.",
            "Corrections are stored with the original answer,",
            "so mistakes stay visible and auditable."]),
        slide("ReceiptLens", [
            "Local VisionPsy2-850M, image before question,",
            "enable_thinking=False, JSON prompts, maths cross-check.",
            "Code, samples and RESULTS.md are in the public repo.",
            "Thank you."]),
    ]
    outdir = os.path.join(HERE, "video_frames")
    os.makedirs(outdir, exist_ok=True)
    for i, s in enumerate(slides):
        s.save(os.path.join(outdir, f"frame_{i}.png"))
    # 6 slides x 15s = 90 seconds, under the 2 minute limit
    cmd = ["ffmpeg", "-y", "-framerate", "1/15",
           "-i", os.path.join(outdir, "frame_%d.png"),
           "-c:v", "libx264", "-r", "30", "-pix_fmt", "yuv420p",
           os.path.join(HERE, "demo.mp4")]
    subprocess.run(cmd, check=True, capture_output=True)
    print("demo.mp4 written (90s)")


if __name__ == "__main__":
    main()
