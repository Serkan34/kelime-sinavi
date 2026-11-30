# Yedek telaffuz: CMU sözlüğü (misaki çalışmazsa)
import os
CONFIG = os.environ.get('KOKORO_CONFIG', 'model/config.json')
CMU = os.environ.get('CMUDICT', 'model/cmudict.dict')
import re, json
VOCAB = json.load(open(CONFIG))['vocab']
D = {}
for ln in open(CMU, encoding='utf-8'):
    ln = ln.split('#')[0].strip()
    if not ln: continue
    w, *ph = ln.split()
    if '(' in w: continue          # ilk telaffuz yeterli
    D[w] = ph
FIX = {'live': 'L IH1 V', 'lives': 'L IH1 V Z', 'read': 'R IY1 D', 'use': 'Y UW1 Z', 'close': 'K L OW1 Z', 'izmir': 'IH1 Z M IH0 R', 'tears': 'T IH1 R Z', 'wind': 'W IH1 N D', 'bow': 'B AW1', 'lead': 'L IY1 D', 'minute': 'M IH1 N AH0 T', 'object': 'AA1 B JH EH0 K T', 'present': 'P R EH1 Z AH0 N T', 'record': 'R EH1 K ER0 D'}
for k, v in FIX.items(): D[k] = v.split()
V = {'AA': 'ɑ', 'AE': 'æ', 'AH': 'ʌ', 'AO': 'ɔ', 'AW': 'W', 'AY': 'I', 'EH': 'ɛ', 'ER': 'ɜɹ', 'EY': 'A', 'IH': 'ɪ', 'IY': 'i', 'OW': 'O', 'OY': 'Y', 'UH': 'ʊ', 'UW': 'u'}
C = {'B': 'b', 'CH': 'ʧ', 'D': 'd', 'DH': 'ð', 'F': 'f', 'G': 'ɡ', 'HH': 'h', 'JH': 'ʤ', 'K': 'k', 'L': 'l', 'M': 'm', 'N': 'n', 'NG': 'ŋ', 'P': 'p', 'R': 'ɹ', 'S': 's', 'SH': 'ʃ', 'T': 't', 'TH': 'θ', 'V': 'v', 'W': 'w', 'Y': 'j', 'Z': 'z', 'ZH': 'ʒ'}
def word_ph(ph):
    out = []
    for i, p in enumerate(ph):
        m = re.match(r'([A-Z]+)(\d?)$', p); b, s = m.group(1), m.group(2)
        if b in V:
            v = V[b]
            if s == '0':
                v = {'AH': 'ə', 'ER': 'ɚ'}.get(b, v)
            mark = 'ˈ' if s == '1' else 'ˌ' if s == '2' else ''
            out.append(mark + v)
        else:
            c = C[b]
            # Amerikan "t" yumuşaması: ünlü + T + vurgusuz ünlü
            if b == 'T' and i > 0 and i + 1 < len(ph) and re.match(r'[A-Z]+\d', ph[i - 1]) and ph[i + 1].endswith('0'):
                c = 'ɾ'
            out.append(c)
    return ''.join(out)
FUNC = set('a an the and or but of to in on at for with from by as is am are was were be been it its i me my you your he him his she her we us our they them their this that these those there do does did have has had can will would should could not no so if than then too very just'.split())
def lookup(w):
    p = _lookup(w)
    if p and w.lower() in FUNC: p = p.replace('ˈ', '').replace('ˌ', '')
    return p
def _lookup(w):
    lw = w.lower().replace('’', "'")
    if lw in D: return word_ph(D[lw])
    for suf, add in (("'s", ['Z']), ("s", ['Z'])):
        if lw.endswith(suf) and lw[:-len(suf)] in D: return word_ph(D[lw[:-len(suf)]] + add)
    return None
TOK = re.compile(r"[A-Za-z]+(?:['’][A-Za-z]+)*|[0-9]+|[.,!?;:—…\"“”()]")
def phonemize(text):
    parts, miss = [], []
    for t in TOK.findall(text.replace('-', ' ')):
        if t[0].isalpha():
            p = lookup(t)
            if p is None: miss.append(t); continue
            parts.append(' ' + p)
        else:
            parts.append(t)
    s = ''.join(parts).strip()
    return s, miss
def ids(s): return [VOCAB[c] for c in s if c in VOCAB]
