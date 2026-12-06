#!/usr/bin/env python3
"""Pull the voice notes the bot saved (GET /voice/inbox + /voice/note/<id>).

Usage:
  VOICE_KEY=... python3 voice_pull.py --out /path/audio [--base https://nilvo-bot.nilvo-ai.workers.dev]

Writes the audio files plus transcripts.json ({stem: text}) for voice_prep.py.
"""
import argparse, json, os, sys, urllib.request

def get(url, key):
    req = urllib.request.Request(url, headers={"authorization": "Bearer " + key})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--base", default="https://nilvo-bot.nilvo-ai.workers.dev")
    a = ap.parse_args()
    key = os.environ.get("VOICE_KEY") or ""
    if len(key) < 20:
        print("VOICE_KEY missing"); return 2
    os.makedirs(a.out, exist_ok=True)
    cur, seen, tr = None, 0, {}
    while True:
        u = a.base + "/voice/inbox" + ("?cursor=" + cur if cur else "")
        j = json.loads(get(u, key))
        for k in j.get("keys", []):
            name = f"{k['id']}.ogg"
            path = os.path.join(a.out, name)
            if not os.path.exists(path):
                open(path, "wb").write(get(a.base + "/voice/note/" + k["id"], key))
                seen += 1
            tr[k["id"]] = (k.get("tr") or "").strip()
        if j.get("done") or not j.get("cursor"):
            break
        cur = j["cursor"]
    json.dump(tr, open(os.path.join(a.out, "transcripts.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({"downloaded": seen, "in_inbox": len(tr)}))
    return 0

if __name__ == "__main__":
    sys.exit(main())
