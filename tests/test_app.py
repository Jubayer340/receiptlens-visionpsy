import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from visionpsy_engine import check_receipt_math, demo_answer, parse_json_answer

SAMPLES = os.path.join(os.path.dirname(__file__), "..", "samples")


def test_parse_json_with_fences():
    data, err = parse_json_answer('```json\n{"total": 960}\n```')
    assert err is None and data["total"] == 960


def test_parse_json_garbage():
    data, err = parse_json_answer("I cannot read this")
    assert data is None and err


def test_math_match():
    r = check_receipt_math({"items": [{"price": 420}, {"price": 540}], "total": 960})
    assert r["status"] == "match"


def test_math_mismatch_flags_model_error():
    r = check_receipt_math({"items": [{"price": 420}, {"price": 540}], "total": 690})
    assert r["status"] == "mismatch"


def test_math_unknown_when_total_missing():
    r = check_receipt_math({"items": [{"price": 85}], "total": None})
    assert r["status"] == "unknown"


def test_demo_samples_exist_and_clear_receipt_adds_up():
    for name in ("receipt_clear.png", "medicine_label.png", "receipt_blurry.png"):
        assert os.path.isfile(os.path.join(SAMPLES, name)), name
        data, err = demo_answer(os.path.join(SAMPLES, name))
        assert err is None and data
    data, _ = demo_answer(os.path.join(SAMPLES, "receipt_clear.png"))
    assert check_receipt_math(data)["status"] == "match"


def test_demo_blurry_marks_unclear_instead_of_guessing():
    data, _ = demo_answer(os.path.join(SAMPLES, "receipt_blurry.png"))
    assert all(i["price"] is None for i in data["items"]) and len(data["unclear"]) >= 2


def test_demo_unknown_photo_refused():
    data, err = demo_answer("/tmp/my_real_photo.jpg")
    assert data is None and "demo mode" in err


def test_parse_repairs_stray_quote_after_number():
    raw = '{"items": [{"name": "Sugar 1kg", "price": 115"}], "total": 960}'
    data, note = parse_json_answer(raw.replace('115}', '115"}'))
    assert data["items"][0]["price"] == 115 and "repaired" in note


def test_math_zero_prices_never_match():
    r = check_receipt_math({"items": [{"price": 0}, {"price": 0}], "total": 0})
    assert r["status"] == "unknown"
