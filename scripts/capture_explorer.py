#!/usr/bin/env python3
"""Capture Studio Explorer screenshots for SWAPBACK demo txs.

Reads tx hashes from tests/studionet-demo-transcript.txt, opens each tx page
through the local CONNECT forwarder (127.0.0.1:8899), verifies FINALIZED
markers in page text, and saves PNGs under screenshots/.
Run with ~/workspace/genlayer/shot-venv/bin/python.
"""
import os
import re
import sys

from playwright.sync_api import sync_playwright

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
CONTRACT = "0x36785a1cE308DAba8416d59baC5E8BF9C336e427"
EXPLORER = "https://explorer-studio.genlayer.com"


def parse_transcript():
    path = os.path.join(ROOT, "tests", "studionet-demo-transcript.txt")
    text = open(path, encoding="utf-8").read()
    picks = {}
    patterns = {
        "01-explorer-deploy": r"deploy: tx=(0x[0-9a-f]{64})",
        "02-explorer-adjudicate-eligible": r"adjudicate swapback-a attempt \d+: tx=(0x[0-9a-f]{64})",
        "03-explorer-reserve": r"reserve A: tx=(0x[0-9a-f]{64})",
        "04-explorer-fulfill": r"fulfill A by operator warehouse: tx=(0x[0-9a-f]{64})",
        "05-explorer-double-reserve-error": r"reserve A again \(expect rejection\): tx=(0x[0-9a-f]{64})",
        "06-explorer-denied-reserve-error": r"reserve B \(expect rejection: not eligible\): tx=(0x[0-9a-f]{64})",
        "07-explorer-expire-hold": r"expire hold D: tx=(0x[0-9a-f]{64})",
    }
    # deploy tx may come from the reuse line
    m = re.search(r"reusing deployed contract .*\(deploy tx (0x[0-9a-f]{64})\)", text)
    if m:
        picks["01-explorer-deploy"] = m.group(1)
    for name, pat in patterns.items():
        if name in picks:
            continue
        m = re.search(pat, text)
        if m:
            picks[name] = m.group(1)
    # adjudicate: use the LAST attempt (the one that produced the verdict)
    all_adj = re.findall(r"adjudicate swapback-a attempt \d+: tx=(0x[0-9a-f]{64})", text)
    if all_adj:
        picks["02-explorer-adjudicate-eligible"] = all_adj[-1]
    return picks


def main():
    picks = parse_transcript()
    print("picks:", picks)
    targets = [(name, f"{EXPLORER}/tx/{tx}") for name, tx in sorted(picks.items())]
    targets.append(("08-explorer-contract", f"{EXPLORER}/address/{CONTRACT}"))
    os.makedirs(os.path.join(ROOT, "screenshots"), exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(
            proxy={"server": "http://127.0.0.1:8899"},
            args=["--no-sandbox"],
        )
        ctx = browser.new_context(ignore_https_errors=True, viewport={"width": 1400, "height": 1000})
        page = ctx.new_page()
        for name, url in targets:
            page.goto(url, wait_until="networkidle", timeout=90000)
            page.wait_for_timeout(4000)
            body = page.inner_text("body")
            markers = [m for m in ("FINALIZED", "FINISHED_WITH_RETURN", "FINISHED_WITH_ERROR",
                                   "MAJORITY_AGREE", "ERROR") if m in body.upper()]
            out = os.path.join(ROOT, "screenshots", f"{name}.png")
            page.screenshot(path=out, full_page=False)
            print(f"{name}: {url} markers={markers} -> {out}")
        browser.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
