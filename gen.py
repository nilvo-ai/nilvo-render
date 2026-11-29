import asyncio, edge_tts, json, subprocess, wave, sys, os
voice = sys.argv[1]
j = json.load(open('/tmp/scenes.json'))
async def main():
    for i, s in enumerate(j['scenes']):
        await edge_tts.Communicate(s.get('say') or s['text'], voice).save(f'/tmp/c{i}.mp3')
asyncio.run(main())
GAP = 0.35
pcm = b''; durs = []
for i in range(len(j['scenes'])):
    subprocess.run(['ffmpeg','-y','-v','error','-i',f'/tmp/c{i}.mp3','-ar','24000','-ac','1','-c:a','pcm_s16le',f'/tmp/c{i}.wav'],check=True)
    w = wave.open(f'/tmp/c{i}.wav'); frames = w.readframes(w.getnframes()); w.close()
    pcm += frames + b'\x00\x00' * int(24000 * GAP); durs.append(len(frames) / 48000 + GAP)
    pcm_len = len(pcm)
w = wave.open('/tmp/a.wav', 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(pcm); w.close()
json.dump(durs, open('/tmp/durs.json', 'w'))
print('total', sum(durs) + 0.6)
