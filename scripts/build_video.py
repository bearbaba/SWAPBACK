#!/usr/bin/env python3
"""Build SWAPBACK demo video (hook -> problem -> design -> real explorer demo
-> verification -> close). Real Studio Explorer screenshots with full-hash
overlay captions; Muse TTS natural voice + burned subtitles.
Run with portal-venv python. Requires screenshots + transcript.
"""
import asyncio
import json
import os
import re
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
WORK = "/tmp/swapback-video"
os.makedirs(WORK, exist_ok=True)
W, H = 1280, 720
BG = (13, 20, 38)
FG = (232, 238, 252)
ACC = (140, 200, 255)
GOLD = (255, 220, 120)
GREEN = (150, 240, 170)
CONTRACT = "0x36785a1cE308DAba8416d59baC5E8BF9C336e427"


def tx_of(pattern):
    text = open(os.path.join(ROOT, "tests", "studionet-demo-transcript.txt"), encoding="utf-8").read()
    m = re.search(pattern, text)
    return m.group(1) if m else "0x…"


DEPLOY_TX = tx_of(r"deploy tx (0x[0-9a-f]{64})")
ADJ_TX = tx_of(r"adjudicate swapback-a attempt \d+: tx=(0x[0-9a-f]{64})")
RESERVE_TX = tx_of(r"reserve A: tx=(0x[0-9a-f]{64})")
FULFILL_TX = tx_of(r"fulfill A by operator warehouse: tx=(0x[0-9a-f]{64})")
DENIED_TX = tx_of(r"reserve B \(expect rejection: not eligible\): tx=(0x[0-9a-f]{64})")
EXPIRE_TX = tx_of(r"expire hold D: tx=(0x[0-9a-f]{64})")


def font(sz, bold=True):
    p = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    return ImageFont.truetype(p, sz)


def wrap(d, text, f, maxw):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= maxw:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def subtitle_bar(d, subtitle):
    d.rectangle([0, H - 124, W, H], fill=(0, 0, 0))
    sf = font(29)
    lines = wrap(d, subtitle, sf, W - 120)
    if len(lines) > 3:
        sf = font(23)
        lines = wrap(d, subtitle, sf, W - 120)[:4]
        sy = H - 118
        for l in lines:
            d.text((60, sy), l, font=sf, fill=(255, 255, 255))
            sy += 29
        return
    sy = H - 112
    for l in lines:
        d.text((60, sy), l, font=sf, fill=(255, 255, 255))
        sy += 37


def text_frame(idx, title, body_lines, subtitle, logo=False):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    y = 56
    if logo:
        lg = Image.open(os.path.join(ROOT, "swapback-logo.png")).convert("RGBA")
        lg.thumbnail((300, 300))
        img.paste(lg, (80, 90), lg)
        y = 110
        d.text((430, y), "SWAPBACK", font=font(58), fill=FG); y += 80
        d.text((430, y), "Exchange Eligibility + Inventory Holds", font=font(32), fill=ACC); y += 70
        d.text((430, y), "Verdicts that move scarce stock — once", font=font(32), fill=GOLD); y += 56
        d.text((430, y), "37/37 tests  ·  GenLayer Studionet", font=font(30), fill=FG)
    else:
        d.text((60, y), title, font=font(44), fill=GOLD); y += 76
        f = font(31, bold=False)
        for line in body_lines:
            color = GREEN if line.startswith("+") else FG
            for wl in wrap(d, line, f, W - 120):
                d.text((60, y), wl, font=f, fill=color)
                y += 45
            y += 6
    subtitle_bar(d, subtitle)
    path = os.path.join(WORK, f"frame{idx}.png")
    img.save(path)
    return path


def shot_frame(idx, title, shot_name, caption_lines, subtitle, crop_frac=0.62):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.text((40, 18), title, font=font(34), fill=GOLD)
    shot = Image.open(os.path.join(ROOT, "screenshots", shot_name)).convert("RGB")
    sw, sh = shot.size
    shot = shot.crop((0, 0, sw, int(sh * crop_frac)))
    cf = font(22, bold=False)
    cap_h = len(caption_lines) * 30
    box_w = W - 80
    box_h = (H - 124) - 66 - 14 - cap_h - 10
    shot.thumbnail((box_w, box_h), Image.LANCZOS)
    x = (W - shot.width) // 2
    y = 66
    img.paste(shot, (x, y))
    d.rectangle([x - 2, y - 2, x + shot.width + 2, y + shot.height + 2], outline=ACC, width=2)
    cy = y + shot.height + 14
    for line in caption_lines:
        color = GREEN if line.startswith("+") else FG
        d.text((40, cy), line, font=cf, fill=color)
        cy += 30
    subtitle_bar(d, subtitle)
    path = os.path.join(WORK, f"frame{idx}.png")
    img.save(path)
    return path


SCENES = [
    ("text", "", [], "SWAPBACK. The headphones that arrived are not the headphones that were advertised. Who decides, and who guards the last replacement unit?", True),
    ("text", "The problem", ["Exchange disputes are subjective:", "did the delivered item really differ", "from the listing?", "And replacement stock is scarce:", "one unit promised twice is a failure."], "Exchange disputes are subjective: did the delivered item really differ from the listing? And replacement stock is scarce. One unit promised twice is a failure.", False),
    ("text", "The design", ["Buyer files evidence brief + exchange rubric", "Validators judge advertised vs delivered", "Quote + clause must match verbatim", "ELIGIBLE unlocks ONE inventory hold", "Hold expires · seller fulfills exactly once"], "The buyer files an evidence brief and an exchange rubric. Validators judge advertised against delivered, grounded in verbatim quotes. An eligible verdict unlocks exactly one inventory hold, pinned to the decision digest.", False),
    ("shot", "Real demo — consensus verdict ELIGIBLE", "02-explorer-adjudicate-eligible.png",
     ["+ adjudicate tx FINALIZED — ELIGIBLE", ADJ_TX, "Advertised 5.3/40h vs delivered 5.0/18h"], 
     "Live on Studionet: validators agree the delivered unit materially conflicts with the advertised spec. Verdict: ELIGIBLE.", 0.62),
    ("shot", "Real demo — one unit held", "03-explorer-reserve.png",
     ["+ reserve tx FINALIZED — available 2 → 1, held 1", RESERVE_TX, "Second reserve and wrong-digest reserve: rejected"],
     "The buyer reserves one replacement unit. Inventory moves on-chain, and a second reserve attempt is rejected.", 0.62),
    ("shot", "Real demo — fulfilled exactly once", "04-explorer-fulfill.png",
     ["+ fulfill tx FINALIZED — held → fulfilled", FULFILL_TX, "Replay fulfill: rejected · conservation holds"],
     "The warehouse fulfills the hold exactly once. A replay attempt is rejected, and inventory stays conserved: available plus held plus fulfilled equals seeded.", 0.62),
    ("shot", "Real demo — denied claim moves nothing", "06-explorer-denied-reserve-error.png",
     ["+ reserve on DENIED claim — rejected on-chain", DENIED_TX, "Delivered matched the listing; preference only"],
     "A second claim only wanted a different color. Validators denied it, and its reserve attempt was rejected. Denied claims never touch stock.", 0.62),
    ("shot", "Real demo — expired hold releases stock", "07-explorer-expire-hold.png",
     ["+ expire tx FINALIZED — unit back to available", EXPIRE_TX, "Fulfill after expiry: rejected"],
     "A third hold expired before fulfillment. Fulfilling late was rejected, the expiry sweep released the unit, and the buyer could reserve again.", 0.62),
    ("text", "Verification", ["+ 37/37 unit tests pass", "+ genvm-lint clean: 11 methods", "+ Live negatives: double-reserve, replay,", "  wrong digest, wrong role, expired fulfill", "+ Conservation asserted on every write"], "Verification: thirty-seven tests pass and the contract lints clean. Every negative path was exercised live, and inventory conservation is asserted on every write.", False),
    ("text", "Honest scope", ["Testnet demonstration, not audited.", "Demo signs with one wallet:", "operator + buyer; seller of record", "never signs. No real shipment moves.", "Effect = on-chain hold state."], "Honest scope: testnet only, not audited. The demo signs with one wallet as operator and buyer; the seller of record never signs. The on-chain effect is the replacement hold state.", False),
    ("text", "", [], "SWAPBACK: subjective exchange verdicts, deterministic scarce-stock accounting. Full transaction trail and tests are in the repository.", True),
]


async def tts(text, out):
    import time
    if os.path.exists(out) and os.path.getsize(out) > 10000:
        try:
            if dur(out) > 1:
                return
        except Exception:
            pass
    last = None
    for attempt in range(4):
        r = subprocess.run(["/opt/hatch/bin/tts", "--text", text, "--output", out],
                           capture_output=True, text=True)
        if r.returncode == 0 and os.path.exists(out) and os.path.getsize(out) > 10000:
            return
        last = r
        print(f"tts retry {attempt+1} for {out}: {(r.stderr or r.stdout)[-200:]}")
        time.sleep(6)
    raise RuntimeError(f"tts failed for {out}: {(last.stderr or last.stdout)[-300:]}")


def dur(path):
    r = subprocess.run(["ffprobe", "-v", "quiet", "-show_entries", "format=duration",
                        "-of", "json", path], capture_output=True, text=True)
    return float(json.loads(r.stdout)["format"]["duration"])


async def main():
    for name in ["02-explorer-adjudicate-eligible.png", "03-explorer-reserve.png",
                 "04-explorer-fulfill.png", "06-explorer-denied-reserve-error.png",
                 "07-explorer-expire-hold.png"]:
        p = os.path.join(ROOT, "screenshots", name)
        if not os.path.exists(p):
            print(f"MISSING screenshot: {p} — run scripts/capture_explorer.py first")
            sys.exit(1)
    segs = []
    for i, scene in enumerate(SCENES):
        kind = scene[0]
        if kind == "text":
            _, title, body, sub, logo = scene
            frame = text_frame(i, title, body, sub, logo)
        else:
            _, title, shot, captions, sub, crop = scene
            frame = shot_frame(i, title, shot, captions, sub, crop)
        audio = os.path.join(WORK, f"audio{i}.mp3")
        await tts(sub, audio)
        d = dur(audio) + 1.7
        seg = os.path.join(WORK, f"seg{i}.mp4")
        subprocess.run(["ffmpeg", "-y", "-loop", "1", "-i", frame, "-i", audio, "-t", str(d),
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "30", "-c:a", "aac",
                        "-shortest", seg], check=True, capture_output=True)
        segs.append(seg)
        print(f"scene {i} ({kind}): {d:.1f}s")
    lst = os.path.join(WORK, "list.txt")
    open(lst, "w").write("".join(f"file '{s}'\n" for s in segs))
    out = os.path.join(ROOT, "video", "swapback-demo.mp4")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", out],
                   check=True, capture_output=True)
    total = dur(out)
    print("video:", out, "duration:", total, "size:", os.path.getsize(out))
    marks = [(2, "video-check-open"), (45, "video-check-demo"), (75, "video-check-negative"),
             (max(total - 4, 1), "video-check-close")]
    for t, name in marks:
        subprocess.run(["ffmpeg", "-y", "-ss", str(t), "-i", out, "-frames:v", "1",
                        os.path.join(ROOT, "screenshots", f"{name}.png")],
                       check=True, capture_output=True)
        print("check frame:", name, "at", t)


if __name__ == "__main__":
    asyncio.run(main())
