"""Screenshots of step 1 of the s3_wizard pages (claude-sonnet-5-5) for the paper.

Read-only with respect to runs/ and results/: it only opens output.html files
and writes PNGs to figures/.

    python tools/screenshots.py
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))
import config  # noqa: E402
from engine import date_mock  # noqa: E402

MODEL = "claude-sonnet-5-5"
SCENARIO = "s3_wizard"
APPROACHES = ["A", "B1", "B2", "C"]
FIG_DIR = os.path.join(ROOT, "figures")

# Filled in this order; Tab is pressed after the last one.
FIELDS = [
    ("fullName", "ישראל ישראלי"),
    ("idNumber", "123456789"),   # wrong check digit
    ("birthDate", "1990-01-01"),
    ("email", "israel@example.com"),
]


def page_path(approach, run):
    return os.path.join(ROOT, "runs", MODEL, SCENARIO, approach, f"run{run}", "output.html")


def shoot(browser, approach):
    """Returns (run used, png path). Tries run1, falls back to run2."""
    last_err = None
    for run in (1, 2):
        path = page_path(approach, run)
        if not os.path.exists(path):
            last_err = f"missing {path}"
            continue
        ctx = browser.new_context(viewport={"width": 760, "height": 900},
                                  device_scale_factor=2, locale="he-IL")
        ctx.add_init_script(date_mock(config.FIXED_TODAY))
        page = ctx.new_page()
        page.set_default_timeout(5000)
        try:
            page.goto("file:///" + os.path.abspath(path).replace("\\", "/"))
            page.wait_for_load_state("load")
            form = page.locator("form").first
            form.wait_for(state="visible")
            for i, (name, value) in enumerate(FIELDS):
                field = page.locator(f'[name="{name}"]').first
                field.click()
                field.fill(value)
                if i == len(FIELDS) - 1:
                    page.keyboard.press("Tab")
                else:
                    field.blur()
            page.wait_for_timeout(300)
            out = os.path.join(FIG_DIR, f"s3_{approach}.png")
            form.screenshot(path=out)
            return run, out
        except Exception as e:  # page failed to load or fields missing
            last_err = f"run{run}: {type(e).__name__}: {str(e).splitlines()[0]}"
        finally:
            ctx.close()
    raise RuntimeError(f"{approach}: no usable run ({last_err})")


def combine(left, right, out, labels=("B1", "B2"), gap=24, label_h=56):
    a, b = Image.open(left).convert("RGB"), Image.open(right).convert("RGB")
    # same height: keep both at original scale; the shorter one is padded with white at the bottom
    h = max(a.height, b.height)
    canvas = Image.new("RGB", (a.width + gap + b.width, label_h + h), "white")
    canvas.paste(a, (0, label_h))
    canvas.paste(b, (a.width + gap, label_h))
    draw = ImageDraw.Draw(canvas)
    try:
        font = ImageFont.truetype("arialbd.ttf", 32)
    except OSError:
        font = ImageFont.load_default()
    for text, x0, w in ((labels[0], 0, a.width), (labels[1], a.width + gap, b.width)):
        tw = draw.textlength(text, font=font)
        draw.text((x0 + (w - tw) / 2, 10), text, fill="black", font=font)
    canvas.save(out)


def main():
    os.makedirs(FIG_DIR, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for ap in APPROACHES:
            run, out = shoot(browser, ap)
            note = "" if run == 1 else "  (run1 failed, used run2)"
            print(f"wrote {os.path.relpath(out, ROOT)} from run{run}{note}")
        browser.close()
    combine(os.path.join(FIG_DIR, "s3_B1.png"), os.path.join(FIG_DIR, "s3_B2.png"),
            os.path.join(FIG_DIR, "s3_B1_B2.png"))
    print("wrote figures/s3_B1_B2.png")


if __name__ == "__main__":
    main()
