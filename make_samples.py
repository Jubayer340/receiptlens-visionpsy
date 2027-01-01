"""Generate fictional sample images for ReceiptLens demo + RESULTS tests.
All names, prices and labels are invented. No real personal data."""
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import os

OUT = os.path.join(os.path.dirname(__file__), "samples")
os.makedirs(OUT, exist_ok=True)
F = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
FB = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
FS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FSB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def receipt():
    img = Image.new("RGB", (640, 860), (250, 248, 240))
    d = ImageDraw.Draw(img)
    y = 40
    d.text((320, y), "Rahim General Store", font=ImageFont.truetype(FB, 34), fill=(20, 20, 20), anchor="ma"); y += 55
    d.text((320, y), "Sonapur Bazar  |  12 Jan 2027", font=ImageFont.truetype(F, 24), fill=(60, 60, 60), anchor="ma"); y += 50
    d.line([(50, y), (590, y)], fill=(120, 120, 120), width=2); y += 30
    items = [("Rice 5kg", "420"), ("Soybean oil 1L", "185"), ("Eggs 12 pcs", "150"),
             ("Milk 1L", "90"), ("Sugar 1kg", "115")]
    for name, price in items:
        d.text((60, y), name, font=ImageFont.truetype(F, 28), fill=(20, 20, 20))
        d.text((580, y), price, font=ImageFont.truetype(F, 28), fill=(20, 20, 20), anchor="ra"); y += 48
    d.line([(50, y), (590, y)], fill=(120, 120, 120), width=2); y += 25
    d.text((60, y), "TOTAL (BDT)", font=ImageFont.truetype(FB, 32), fill=(20, 20, 20))
    d.text((580, y), "960", font=ImageFont.truetype(FB, 32), fill=(20, 20, 20), anchor="ra"); y += 60
    d.text((320, y), "Paid: Cash   Thank you", font=ImageFont.truetype(F, 24), fill=(60, 60, 60), anchor="ma")
    img.save(os.path.join(OUT, "receipt_clear.png"))


def medicine():
    img = Image.new("RGB", (720, 520), (235, 244, 248))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([30, 30, 690, 490], 28, fill=(255, 255, 255), outline=(30, 110, 150), width=5)
    d.rectangle([30, 30, 690, 130], fill=(30, 110, 150))
    d.text((360, 55), "ParaCare 500 mg", font=ImageFont.truetype(FSB, 44), fill=(255, 255, 255), anchor="ma")
    d.text((360, 105), "Paracetamol tablets  |  10 tablets", font=ImageFont.truetype(FS, 24), fill=(220, 240, 250), anchor="ma")
    lines = ["Dosage: 1 tablet every 6 hours", "Maximum: 8 tablets in 24 hours",
             "Expiry: 08 / 2028", "Batch: PC-2417  (fictional sample)"]
    y = 170
    for ln in lines:
        d.text((70, y), ln, font=ImageFont.truetype(FS, 30), fill=(25, 40, 55)); y += 62
    d.text((70, y + 10), "Keep away from children", font=ImageFont.truetype(FSB, 28), fill=(180, 40, 40))
    img.save(os.path.join(OUT, "medicine_label.png"))


def blurry():
    img = Image.new("RGB", (640, 860), (248, 246, 238))
    d = ImageDraw.Draw(img)
    y = 40
    d.text((320, y), "City Pharmacy", font=ImageFont.truetype(FB, 34), fill=(20, 20, 20), anchor="ma"); y += 60
    items = [("Vitamin C", "270"), ("Hand soap", "85"), ("Toothpaste", "145"), ("Bandage", "60")]
    for name, price in items:
        d.text((60, y), name, font=ImageFont.truetype(F, 30), fill=(20, 20, 20))
        d.text((580, y), price, font=ImageFont.truetype(F, 30), fill=(20, 20, 20), anchor="ra"); y += 55
    y += 20
    d.text((60, y), "TOTAL", font=ImageFont.truetype(FB, 34), fill=(20, 20, 20))
    d.text((580, y), "560", font=ImageFont.truetype(FB, 34), fill=(20, 20, 20), anchor="ra")
    # coffee stain over part of the price column + blur = the tricky case
    d.ellipse([470, 95, 660, 285], fill=(196, 160, 110))
    img = img.filter(ImageFilter.GaussianBlur(3.2))
    img = img.crop((0, 0, 600, 700)).resize((640, 746))
    img.save(os.path.join(OUT, "receipt_blurry.png"))


if __name__ == "__main__":
    receipt(); medicine(); blurry()
    print("samples written to", OUT)
