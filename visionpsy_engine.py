"""VisionPsy2 engine for ReceiptLens.

Real mode loads QVAC VisionPsy2 (qvac/VisionPsy2-850M by default) with
Hugging Face Transformers, image before question, enable_thinking=False,
exactly as the official example recommends.

Demo mode exists only so the UI can be tried without the model weights.
Demo answers are fixed text for the three bundled fictional samples and are
always labelled DEMO in the UI and in exports. They are never presented as
model output.
"""
import json
import os
import re

MODEL_ID = os.environ.get("VISIONPSY_MODEL", "qvac/VisionPsy2-850M")

PROMPTS = {
    "receipt": (
        "Read this receipt photo. Reply with JSON only, keys: store, date, "
        "items (list of {name, price}), total, currency, unclear (list of "
        "anything you cannot read confidently). Use null for values you "
        "cannot read. Do not guess digits."
    ),
    "label": (
        "Read this product or medicine label. Reply with JSON only, keys: "
        "product, strength, dosage, maximum, expiry, warnings (list), "
        "unclear (list of anything you cannot read confidently). Use null "
        "for values you cannot read. Do not guess."
    ),
    "sign": (
        "Read this sign or notice. Reply with JSON only, keys: title, "
        "lines (list of the text lines), action_needed, unclear (list of "
        "anything you cannot read confidently). Use null when unsure."
    ),
    "ask": "Answer the question about this image in one or two short sentences. If you cannot tell from the image, say so plainly.",
}


class VisionPsyEngine:
    """Lazy loader so importing this module never downloads weights."""

    def __init__(self, model_id=MODEL_ID):
        self.model_id = model_id
        self._model = None
        self._processor = None

    def available(self):
        try:
            import torch  # noqa: F401
            import transformers  # noqa: F401
            return True
        except Exception:
            return False

    def load(self):
        if self._model is not None:
            return
        import torch
        from transformers import AutoModelForImageTextToText, AutoProcessor

        self._processor = AutoProcessor.from_pretrained(self.model_id)
        self._model = AutoModelForImageTextToText.from_pretrained(
            self.model_id, dtype=torch.bfloat16, device_map="auto"
        )

    def ask(self, image_path, question, max_new_tokens=320):
        """Image first, then question, enable_thinking=False (official setup)."""
        self.load()
        from PIL import Image

        image = Image.open(image_path).convert("RGB")
        messages = [{
            "role": "user",
            "content": [
                {"type": "image", "image": image},
                {"type": "text", "text": question},
            ],
        }]
        inputs = self._processor.apply_chat_template(
            messages, add_generation_prompt=True, tokenize=True,
            return_dict=True, return_tensors="pt", enable_thinking=False,
        ).to(self._model.device)
        output = self._model.generate(
            **inputs, max_new_tokens=max_new_tokens, do_sample=False
        )
        trimmed = output[:, inputs["input_ids"].shape[1]:]
        return self._processor.batch_decode(
            trimmed, skip_special_tokens=True
        )[0].strip()


def parse_json_answer(raw):
    """Best-effort JSON extraction; returns (data, error)."""
    if not raw:
        return None, "empty answer"
    text = raw.strip()
    text = re.sub(r"^```(?:json)?|```$", "", text, flags=re.M).strip()
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        return None, "no JSON object in answer"
    try:
        return json.loads(text[start:end + 1]), None
    except json.JSONDecodeError as exc:
        return None, f"invalid JSON: {exc}"


def check_receipt_math(data):
    """Cross-check item prices against the stated total.

    This is the app layer catching model mistakes: if the numbers do not
    add up, the user is told to verify instead of trusting the total.
    """
    if not isinstance(data, dict):
        return {"status": "unknown", "detail": "no structured data"}
    items = data.get("items") or []
    prices = []
    for it in items:
        try:
            prices.append(float(str(it.get("price")).replace(",", "")))
        except (TypeError, ValueError, AttributeError):
            pass
    try:
        total = float(str(data.get("total")).replace(",", ""))
    except (TypeError, ValueError):
        total = None
    if total is None or not prices:
        return {"status": "unknown", "detail": "total or item prices missing",
                "items_sum": sum(prices) if prices else None, "total": total}
    s = round(sum(prices), 2)
    if abs(s - total) < 0.01:
        return {"status": "match", "detail": f"items add up to {s:g}",
                "items_sum": s, "total": total}
    return {"status": "mismatch",
            "detail": f"items add up to {s:g} but total says {total:g} - please verify",
            "items_sum": s, "total": total}


# --- Demo mode: fixed answers for the three bundled fictional samples only.
DEMO_ANSWERS = {
    "receipt_clear.png": {
        "store": "Rahim General Store", "date": "12 Jan 2027",
        "items": [{"name": "Rice 5kg", "price": 420},
                  {"name": "Soybean oil 1L", "price": 185},
                  {"name": "Eggs 12 pcs", "price": 150},
                  {"name": "Milk 1L", "price": 90},
                  {"name": "Sugar 1kg", "price": 115}],
        "total": 960, "currency": "BDT", "unclear": [],
    },
    "medicine_label.png": {
        "product": "ParaCare", "strength": "500 mg",
        "dosage": "1 tablet every 6 hours",
        "maximum": "8 tablets in 24 hours", "expiry": "08 / 2028",
        "warnings": ["Keep away from children"], "unclear": [],
    },
    "receipt_blurry.png": {
        "store": "City Pharmacy", "date": None,
        "items": [{"name": "Vitamin C", "price": None},
                  {"name": "Hand soap", "price": None},
                  {"name": "Toothpaste", "price": None},
                  {"name": "Bandage", "price": None}],
        "total": 560, "currency": "BDT",
        "unclear": ["All item prices covered by stain or cropped",
                    "Total 560 is blurry - verify before saving",
                    "Date not visible"],
    },
}


def demo_answer(image_path):
    name = os.path.basename(image_path)
    data = DEMO_ANSWERS.get(name)
    if data is None:
        return None, "demo mode only knows the three bundled samples; load the real model for your own photo"
    return json.loads(json.dumps(data)), None
