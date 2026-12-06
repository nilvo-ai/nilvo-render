#!/usr/bin/env python3
"""Voice corpus prep for Nilvo's own voice model.

Input:  a folder of recordings (wav/m4a/mp3/ogg/opus) plus optional transcripts.
Output: 22050 Hz mono 16-bit WAV clips of 3-15 s, metadata.csv (file|text), report.json.

Key-free by default. If GROQ_API_KEY (or LLM_API_KEY) is set, long files are split at
silence and each piece is transcribed with Whisper; without a key those pieces are
listed in needs_stt.csv and no metadata row is written for them (fail-closed).

Usage:
  python3 voice_prep.py --in /path/audio --out /path/voice_ds \
      [--transcripts /path/transcripts.json] [--min-total-min 5]
"""
import argparse, csv, json, os, re, shutil, subprocess, sys, tempfile

SR = 22050
MIN_S, MAX_S = 3.0, 15.0
AUDIO_EXT = {".wav", ".m4a", ".mp3", ".ogg", ".oga", ".opus", ".aac", ".flac", ".mp4"}


def run(cmd):
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if p.returncode != 0:
        raise RuntimeError(" ".join(cmd[:3]) + " failed: " + (p.stderr or "").strip()[-300:])
    return p.stdout


def dur(path):
    out = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
               "default=nw=1:nk=1", path]).strip()
    return float(out or 0)


def norm(src, dst):
    """22.05 kHz mono s16, EBU R128 loudness normalised, silent edges trimmed."""
    trim = ("silenceremove=start_periods=1:start_silence=0.10:start_threshold=-45dB,"
            "areverse,silenceremove=start_periods=1:start_silence=0.10:start_threshold=-45dB,areverse")
    run(["ffmpeg", "-y", "-v", "error", "-i", src,
         "-af", trim + ",loudnorm=I=-23:TP=-2:LRA=11",
         "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le", dst])


def silences(path):
    p = subprocess.run(["ffmpeg", "-v", "info", "-i", path, "-af",
                        "silencedetect=noise=-40dB:d=0.45", "-f", "null", "-"],
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    marks = [float(m) for m in re.findall(r"silence_end: ([0-9.]+)", p.stderr)]
    return marks


def cut(src, dst, start, end):
    run(["ffmpeg", "-y", "-v", "error", "-i", src, "-ss", f"{start:.3f}", "-to", f"{end:.3f}",
         "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le", dst])


def clip_stats(path):
    """peak and mean level from ffmpeg volumedetect (no numpy needed)."""
    p = subprocess.run(["ffmpeg", "-v", "info", "-i", path, "-af", "volumedetect", "-f", "null", "-"],
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    mx = re.search(r"max_volume: (-?[0-9.]+) dB", p.stderr)
    mean = re.search(r"mean_volume: (-?[0-9.]+) dB", p.stderr)
    return (float(mx.group(1)) if mx else -99.0), (float(mean.group(1)) if mean else -99.0)


def stt(path, key):
    if not key:
        return ""
    try:
        p = subprocess.run(["curl", "-s", "-m", "60", "https://api.groq.com/openai/v1/audio/transcriptions",
                            "-H", "authorization: Bearer " + key,
                            "-F", "file=@" + path, "-F", "model=whisper-large-v3",
                            "-F", "language=ar", "-F", "response_format=json"],
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        return (json.loads(p.stdout or "{}").get("text") or "").strip()
    except Exception:
        return ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", required=True)
    ap.add_argument("--out", dest="out", required=True)
    ap.add_argument("--transcripts", default="")
    ap.add_argument("--min-total-min", type=float, default=5.0)
    a = ap.parse_args()

    key = os.environ.get("GROQ_API_KEY") or os.environ.get("LLM_API_KEY") or ""
    tr_map = {}
    if a.transcripts and os.path.exists(a.transcripts):
        raw = json.load(open(a.transcripts, encoding="utf-8"))
        tr_map = {os.path.splitext(k)[0]: v for k, v in raw.items()} if isinstance(raw, dict) else {}

    os.makedirs(a.out, exist_ok=True)
    wav_dir = os.path.join(a.out, "wavs")
    os.makedirs(wav_dir, exist_ok=True)
    rows, rejected, needs = [], [], []
    tmp = tempfile.mkdtemp()
    files = sorted(f for f in os.listdir(a.inp) if os.path.splitext(f)[1].lower() in AUDIO_EXT)

    for i, f in enumerate(files):
        src = os.path.join(a.inp, f)
        stem = os.path.splitext(f)[0]
        work = os.path.join(tmp, f"n{i}.wav")
        try:
            norm(src, work)
        except Exception as e:
            rejected.append({"file": f, "why": "normalise failed: " + str(e)[:120]})
            continue
        d = dur(work)
        base_text = (tr_map.get(stem) or "").strip()

        # one clean clip: keep as is when it is inside the length window and has text
        if MIN_S <= d <= MAX_S:
            piece = os.path.join(wav_dir, f"clip{i:04d}.wav")
            shutil.copy(work, piece)
            text = base_text or stt(piece, key)
            peak, mean = clip_stats(piece)
            if not text:
                needs.append({"file": f, "why": "no transcript"})
                os.remove(piece)
                continue
            if peak > -0.2:
                rejected.append({"file": f, "why": f"clipping (peak {peak} dB)"})
                os.remove(piece)
                continue
            if mean < -45:
                rejected.append({"file": f, "why": f"too quiet (mean {mean} dB)"})
                os.remove(piece)
                continue
            rows.append({"file": os.path.basename(piece), "text": text, "seconds": round(d, 2)})
            continue

        if d < MIN_S:
            rejected.append({"file": f, "why": f"too short ({d:.1f}s)"})
            continue

        # long file: cut at silences into 3-15 s pieces
        marks = silences(work)
        if not marks:  # no usable pauses: fixed 10 s windows
            marks = [x for x in range(10, int(d), 10)]
        bounds = [0.0] + marks + [d]
        start, n = 0.0, 0
        for b in bounds[1:]:
            if b - start >= MIN_S or b == bounds[-1]:
                end = min(b, d)
                if end - start < MIN_S:
                    start = end
                    continue
                piece = os.path.join(wav_dir, f"clip{i:04d}_{n}.wav")
                cut(work, piece, start, end)
                start = end
                n += 1
                pd = dur(piece)
                text = stt(piece, key) if key else ""
                if not text:
                    needs.append({"file": os.path.basename(piece), "why": "no transcript"})
                    continue
                peak, mean = clip_stats(piece)
                if peak > -0.2 or mean < -45 or not (MIN_S <= pd <= MAX_S):
                    rejected.append({"file": os.path.basename(piece),
                                     "why": f"qc peak={peak} mean={mean} dur={pd:.1f}"})
                    continue
                rows.append({"file": os.path.basename(piece), "text": text, "seconds": round(pd, 2)})

    total_min = sum(r["seconds"] for r in rows) / 60.0
    meta = os.path.join(a.out, "metadata.csv")
    with open(meta, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="|")
        for r in rows:
            w.writerow([r["file"], r["text"]])
    if needs:
        with open(os.path.join(a.out, "needs_stt.csv"), "w", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh); w.writerow(["file", "why"])
            for r in needs:
                w.writerow([r["file"], r["why"]])
    report = {"files_in": len(files), "clips_kept": len(rows), "minutes": round(total_min, 2),
              "rejected": rejected, "needs_transcript": len(needs),
              "avg_clip_seconds": round(total_min * 60 / len(rows), 2) if rows else 0,
              "target_minutes": {"ok": total_min >= a.min_total_min,
                                 "have": round(total_min, 2), "need": a.min_total_min}}
    json.dump(report, open(os.path.join(a.out, "report.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print(json.dumps({k: report[k] for k in ("files_in", "clips_kept", "minutes", "avg_clip_seconds", "needs_transcript")}, ensure_ascii=False))
    print("rejected:", len(rejected), "| target:", report["target_minutes"])
    return 0 if rows else 1


if __name__ == "__main__":
    sys.exit(main())
