# Word Deck: doğal sesleri üretir (GitHub Actions'ta çalışır). Kullanım: python sesler_uret.py <parça_no> <parça_sayısı>
import sys, os, json, re, subprocess, time
import numpy as np, onnxruntime as ort
shard, nshard = int(sys.argv[1]), int(sys.argv[2])
VOICES = {'a': 'af_heart', 'm': 'am_michael'}
items = json.load(open('sesler_liste.json', encoding='utf-8'))
order = sorted(range(len(items)), key=lambda i: len(items[i][1]))
mine = [i for n, i in enumerate(order) if n % nshard == shard]
VOCAB = json.load(open('model/config.json'))['vocab']
try:
    from misaki import en, espeak
    try: fb = espeak.EspeakFallback(british=False)
    except Exception as e: print('espeak yok:', e); fb = None
    G2P = en.G2P(trf=False, british=False, fallback=fb)
    def phon(t):
        try:
            p = G2P(t)[0]
            if p and p.strip(): return p
        except Exception: pass
        import sesler_g2p
        return sesler_g2p.phonemize(t)[0]
    print('telaffuz: misaki')
except Exception as e:
    print('misaki yok, CMU sözlüğü kullanılıyor:', e)
    import sesler_g2p
    def phon(t): return sesler_g2p.phonemize(t)[0]
so = ort.SessionOptions(); so.intra_op_num_threads = os.cpu_count() or 2
# Tam (sıkıştırılmamış) model daha doğal konuşuyor; inmezse küçük int8 modele dönülür.
MODEL = 'model/kokoro-v1.0.int8.onnx'
try:
    import urllib.request
    full = 'model/kokoro-v1.0.onnx'
    if not os.path.exists(full):
        urllib.request.urlretrieve('https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx', full)
    if os.path.getsize(full) > 200 * 1024 * 1024: MODEL = full
except Exception as e:
    print('tam model inmedi, int8 kullanılıyor:', e, flush=True)
print('model:', MODEL, flush=True)
S = ort.InferenceSession(MODEL, so, providers=['CPUExecutionProvider'])
VO = np.load('model/voices-v1.0.bin')
def ids(p): return [VOCAB[c] for c in p if c in VOCAB]
# Konuşma hızı: 1.0 modelin normal hızı. Öğrenciler için biraz yavaş.
HIZ = 0.88
# Modelin giriş adları sürüme göre değişiyor (input_ids / tokens): modelden okunur.
IN = {x.name: x for x in S.get_inputs()}
print('model girişleri:', [(x.name, x.type, x.shape) for x in S.get_inputs()], flush=True)
K_TOK = next(n for n in IN if 'token' in n or 'input' in n)
K_STY = next(n for n in IN if 'style' in n)
K_SPD = next((n for n in IN if 'speed' in n), None)
# Model kesirli hız almıyorsa yavaşlatma ffmpeg ile yapılır (ses inceltmeden)
SPD_FLOAT = bool(K_SPD) and 'int' not in IN[K_SPD].type
print('hız:', HIZ, 'model içinde' if SPD_FLOAT else 'ffmpeg ile', flush=True)
def run(tk, voice):
    st = np.asarray(VO[voice][len(tk)], dtype=np.float32).reshape(1, -1)
    feed = {K_TOK: np.array([[0] + tk + [0]], dtype=np.int64), K_STY: st}
    if K_SPD:
        feed[K_SPD] = np.array([1], dtype=np.int32) if 'int' in IN[K_SPD].type else np.array([HIZ], dtype=np.float32)
    out = S.run(None, feed)[0]
    return np.asarray(out, dtype=np.float32).reshape(-1)
def synth(text, voice):
    # Noktalamasız tek kelimelerin sonunda model fazladan bir ses ("bed" -> "bedi") çıkarıyor;
    # sonuna nokta koyunca söz düzgün bitiyor. Anahtar (metnin kendisi) değişmez.
    if not re.search(r'[.!?…]["”’)\]]*$', text.strip()): text = text.strip() + '.'
    p = phon(text)
    tk = ids(p)
    if len(tk) <= 500: return run(tk, voice)
    # çok uzun cümle: virgüllerden böl
    parts, cur = [], ''
    for piece in re.split(r'(?<=[,;:])\s+', text):
        if cur and len(ids(phon(cur + ' ' + piece))) > 480: parts.append(cur); cur = piece
        else: cur = (cur + ' ' + piece).strip()
    if cur: parts.append(cur)
    gap = np.zeros(int(24000 * 0.12), dtype=np.float32)
    return np.concatenate(sum([[run(ids(phon(x))[:500], voice), gap] for x in parts], []))
def trim(w):
    a = np.abs(w); idx = np.where(a > 0.008)[0]
    if not len(idx): return w
    w = w[max(0, idx[0] - 600):idx[-1] + 1800]
    pk = float(np.abs(w).max()) or 1.0
    return w * min(4.0, 0.9 / pk)
os.makedirs('clips', exist_ok=True)
t0 = time.time(); bad = []
for n, i in enumerate(mine):
    v, text, pack = items[i]
    try:
        w = trim(synth(text, VOICES.get(v, 'af_heart')))
        pcm = (np.clip(w, -1, 1) * 32767).astype('<i2').tobytes()
        subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-f', 's16le', '-ar', '24000', '-ac', '1', '-i', 'pipe:0'] + ([] if SPD_FLOAT else ['-af', 'atempo=%.2f' % HIZ]) + [
                        '-c:a', 'libopus', '-b:a', '24k', '-application', 'audio', '-frame_duration', '40', f'clips/{i}.ogg'], input=pcm, check=True)
    except Exception as e:
        bad.append([i, text, str(e)[:300]])
        if len(bad) <= 3: print('HATA:', repr(text[:60]), str(e)[:300], flush=True)
        if n >= 30 and len(bad) > n * 0.5:
            print('Parçaların çoğu hata veriyor, durduruluyor. İlk hata:', bad[0][2]); sys.exit(1)
    if n % 100 == 0: print(n, '/', len(mine), round(time.time() - t0), 'sn', flush=True)
json.dump(bad, open(f'clips/hata_{shard}.json', 'w'), ensure_ascii=False)
print('bitti', len(mine), 'parça, hata', len(bad), round(time.time() - t0), 'sn')
if len(bad) > len(mine) * 0.05: sys.exit(1)
