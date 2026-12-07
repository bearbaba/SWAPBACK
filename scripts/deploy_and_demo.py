"""SWAPBACK Studionet deploy + full demo (07/12/2026).

Muse wallet is operator + buyer; seller of record is Pham's main address
(never signs; operator fulfills as warehouse agent). Claim C is filed by the
operator on behalf of Pham's address as buyer so a live wrong-role reserve
rejection can be shown. Every write waits for finalization; expected
rejections are recorded with real receipt status. Adjudication retries only
while no verdict is recorded (MAJORITY_DISAGREE leaves status FILED).
"""
import hashlib
import json
import os
import sys
import time

from genlayer_py import create_account, create_client
from genlayer_py.chains import studionet

KEY_PATH = os.path.expanduser("~/.local/share/open-math/muse-agent.key")
EXPECTED = "0x5ca25dEE4373049BC99767Ea64644FC97a2b9CF0"
SELLER = "0x4c7cb73ac8f8999af21cfc9ff4cf2333a9508dcb"  # Pham main, seller of record, never signs
SKU = "SKU-HEADPHONES-X2"
RUBRIC = ("Exchange is eligible when the delivered item materially conflicts with the "
          "advertised specification. Preference changes without a specification "
          "conflict are not eligible.")
BRIEF_A = ("Listing advertised: Bluetooth 5.3 with multipoint and 40 hours battery. "
           "Delivered unit: Bluetooth 5.0, no multipoint, 18 hours battery.")
BRIEF_B = ("Listing advertised: Bluetooth 5.3 with multipoint and 40 hours battery. "
           "Delivered unit: Bluetooth 5.3 with multipoint and 40 hours battery. "
           "Buyer prefers a different color.")
BRIEF_D = ("Listing advertised: noise cancelling depth 42dB and USB-C fast charge. "
           "Delivered unit: noise cancelling depth 25dB and micro-USB charging.")
CONTRACT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "contracts",
                             "SwapbackExchange.py")


def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def load_account():
    with open(KEY_PATH, "r", encoding="utf-8") as fh:
        key = fh.read().strip()
    acct = create_account(key)
    assert acct.address.lower() == EXPECTED.lower(), f"wallet mismatch: {acct.address}"
    return acct


def main() -> int:
    account = load_account()
    me = account.address
    client = create_client(chain=studionet, account=account)
    log = []

    def note(line):
        print(line, flush=True)
        log.append(line)

    def wait_final(tx):
        for attempt in range(12):
            try:
                return client.wait_for_transaction_receipt(tx, wait_until="finalized", retries=300)
            except Exception as e:
                print(f"wait retry {attempt+1} for {tx}: {str(e)[:120]}", flush=True)
                time.sleep(10)
        raise RuntimeError(f"could not confirm finalization of {tx}")

    def fees():
        est = client.estimate_transaction_fees()
        return {"distribution": est["distribution"], "feeValue": est["feeValue"]}

    def write(label, addr, fn, args):
        nonlocal client
        last = None
        for attempt in range(10):
            try:
                tx = client.write_contract(address=addr, function_name=fn, args=args,
                                           account=account, fees=fees())
                break
            except Exception as e:
                last = e
                if "NonceTooLow" in str(e) or "nonce" in str(e).lower():
                    note(f"{label}: nonce contention, retry {attempt+1}")
                    time.sleep(8)
                    client = create_client(chain=studionet, account=account)
                    continue
                raise
        else:
            raise RuntimeError(f"write failed after nonce retries: {last}")
        receipt = wait_final(tx)
        note(f"{label}: tx={tx} status={receipt.get('status')} result={receipt.get('result')}")
        return tx, receipt

    def read(addr, fn, args):
        out = client.read_contract(address=addr, function_name=fn, args=args, account=account)
        note(f"read {fn}{args} -> {out}")
        return out

    def claim(addr, cid):
        return json.loads(read(addr, "get_claim", [cid]))

    def adjudicate(addr, cid):
        for attempt in range(1, 7):
            write(f"adjudicate {cid} attempt {attempt}", addr, "adjudicate", [cid])
            c = claim(addr, cid)
            if c["status"] in ("ELIGIBLE", "DENIED"):
                note(f"{cid} verdict: {c['status']} quote={c['quote']!r} digest={c['decision_digest']}")
                return c
            note(f"{cid} still {c['status']} after attempt {attempt} (no verdict recorded)")
        raise RuntimeError(f"adjudication never produced a verdict for {cid}")

    note(f"wallet: {me}")
    existing = os.environ.get("SWAPBACK_CONTRACT", "").strip()
    if existing:
        addr = existing
        deploy_tx = os.environ.get("SWAPBACK_DEPLOY_TX", "")
        note(f"reusing deployed contract {addr} (deploy tx {deploy_tx})")
    else:
        with open(CONTRACT_PATH, "r", encoding="utf-8") as fh:
            code = fh.read()
        deploy_tx = client.deploy_contract(code=code, account=account, args=[], fees=fees())
        receipt = wait_final(deploy_tx)
        note(f"deploy: tx={deploy_tx} status={receipt.get('status')} result={receipt.get('result')}")
        addr = receipt.get("to_address") or receipt.get("recipient")
        if not addr:
            raise RuntimeError("deployed contract address not found in receipt")
    note(f"contract: {addr}")
    read(addr, "get_protocol_version", [])
    read(addr, "get_stats", [])

    inv0 = read(addr, "get_inventory", [SKU])
    if not inv0:
        write("seed inventory 2 units", addr, "seed_inventory", [SKU, 2])
        read(addr, "get_inventory", [SKU])
    else:
        note("inventory already seeded; resuming")

    def file(label, cid, args):
        existing = read(addr, "get_claim", [cid])
        if existing:
            note(f"{label}: claim {cid} already filed; resuming")
            return
        write(label, addr, "file_claim", args)

    # Claim A: eligible -> reserve -> double-reserve ERROR -> fulfill -> replay ERROR
    file("file claim A", "swapback-a",
          ["swapback-a", me, SELLER, SKU, sha("snapshot-a"), BRIEF_A, RUBRIC])
    ca = adjudicate(addr, "swapback-a")
    write("reserve A (wrong digest, expect rejection)", addr, "reserve",
          ["swapback-a", "0" * 64, 3600])
    write("reserve A", addr, "reserve", ["swapback-a", ca["decision_digest"], 3600])
    read(addr, "get_inventory", [SKU])
    write("reserve A again (expect rejection)", addr, "reserve",
          ["swapback-a", ca["decision_digest"], 3600])
    write("fulfill A by operator warehouse", addr, "fulfill", ["swapback-a"])
    read(addr, "get_inventory", [SKU])
    write("fulfill A replay (expect rejection)", addr, "fulfill", ["swapback-a"])
    claim(addr, "swapback-a")

    # Claim B: denied -> reserve ERROR
    file("file claim B", "swapback-b",
          ["swapback-b", me, SELLER, SKU, sha("snapshot-b"), BRIEF_B, RUBRIC])
    cb = adjudicate(addr, "swapback-b")
    write("reserve B (expect rejection: not eligible)", addr, "reserve",
          ["swapback-b", cb["decision_digest"], 3600])
    read(addr, "get_inventory", [SKU])

    # Claim C: operator files for Pham-as-buyer -> reserve by Muse ERROR (wrong role) -> cancel
    file("file claim C for buyer-of-record", "swapback-c",
          ["swapback-c", SELLER, me, SKU, sha("snapshot-c"), BRIEF_A, RUBRIC])
    cc = adjudicate(addr, "swapback-c")
    write("reserve C by non-buyer (expect rejection)", addr, "reserve",
          ["swapback-c", cc["decision_digest"], 3600])
    write("cancel C by operator", addr, "cancel", ["swapback-c"])
    claim(addr, "swapback-c")

    # Claim D: eligible -> short hold -> expired fulfill ERROR -> expire releases -> re-reserve -> cancel
    file("file claim D", "swapback-d",
          ["swapback-d", me, SELLER, SKU, sha("snapshot-d"), BRIEF_D, RUBRIC])
    cd = adjudicate(addr, "swapback-d")
    write("reserve D short hold 30s", addr, "reserve", ["swapback-d", cd["decision_digest"], 30])
    read(addr, "get_inventory", [SKU])
    note("waiting 45s for hold expiry...")
    time.sleep(45)
    write("fulfill D after expiry (expect rejection)", addr, "fulfill", ["swapback-d"])
    write("expire hold D", addr, "expire_hold", ["swapback-d"])
    read(addr, "get_inventory", [SKU])
    claim(addr, "swapback-d")
    write("re-reserve D", addr, "reserve", ["swapback-d", cd["decision_digest"], 3600])
    write("cancel D by buyer", addr, "cancel", ["swapback-d"])
    read(addr, "get_inventory", [SKU])
    claim(addr, "swapback-d")
    read(addr, "get_stats", [])

    out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests",
                            "studionet-demo-transcript.txt")
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(log) + "\n")
    note(f"transcript: {out_path}")
    note(f"CONTRACT_ADDRESS={addr}")
    note(f"DEPLOY_TX={deploy_tx}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
