"""Dublagem v10: ElevenLabs Eleven v3, voz Callum com marcação de rouquidão, tom +3 semitons.

Uso (na raiz do repositório):
    python -I tools/dub/eleven/build_eleven.py [--reuse]   # --reuse não chama a API de novo

Gera em tools/dub/eleven/out/v10/: glitch_voice.mp3, mantis.mp4, tim.json e as falas soltas.
A chave fica em ~/.config/elevenlabs/key.txt (nunca no repositório).
"""
import json, os, subprocess, sys, pathlib

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
OUT = HERE / 'out' / 'v10'
OUT.mkdir(parents=True, exist_ok=True)
SRC_VIDEO = pathlib.Path(os.path.expanduser('~/Downloads/videoplayback.mp4'))  # cena do Mantis (fornecida pelo usuário)

VOICE = 'N2lVS1w4EtoT3dr4eOWO'  # Callum - Husky Trickster (premade)
TAG = '[raspy, husky voice] '
SETTINGS = {'stability': 0.5}
PITCH = 2 ** (3 / 12)  # +3 semitons, mesma duração

GLITCH = [
    '[sinister whisper] Eu vejo... dentro da mente dele! [intrigued] E vejo uma palestra... sobre jogos de luta!',
    '[shouting] Chega! [menacing] A partir de agora, esta apresentação pertence à Foxhound! [maniacal laugh] Ha, ha, ha!',
]
MANTIS = [
    '[mocking] Frame data? Você ia explicar que um soco fraco sai em quatro frames... [incredulous] Numa festa! [sarcastic] Fascinante.',
    '[mocking] Hitbox! Hurtbox! Pushbox! [whispers] Três caixinhas invisíveis... [teasing] Você ia desenhar todas, não ia?',
    '[mocking] Ia contar que o combo nasceu de um bug do Street Fighter dois. [flatly] Eu vi. [yawns] Eu bocejei!',
    '[triumphant] Eu li o seu memory card! [mocking] Centenas de horas no modo treino, batendo num boneco que não revida! [maniacal laugh] Ha, ha, ha!',
]

TRIM = ('silenceremove=start_periods=1:start_threshold=-45dB,areverse,'
        'silenceremove=start_periods=1:start_threshold=-45dB,areverse')
# Efeito leve de "voz psíquica": um eco curto e um pouco de brilho. Sem camada grave, para a voz continuar aguda.
FX = f'asetrate=44100*{PITCH:.4f},aresample=44100,atempo={1/PITCH:.4f},aexciter=amount=1.5:drive=4,aecho=0.8:0.5:55|140:0.18|0.08,highpass=f=90,alimiter=limit=0.95'


def run(a):
    subprocess.run(a, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def dur(f):
    return float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(f)]))


def sil(name, sec):
    p = OUT / name
    run(['ffmpeg', '-y', '-f', 'lavfi', '-t', f'{sec:.3f}', '-i', 'anullsrc=r=44100:cl=stereo', '-c:a', 'pcm_s16le', str(p)])
    return p


def line(tag, text, reuse):
    mp = OUT / f'{tag}_raw.mp3'
    if not (reuse and mp.exists()):
        import el
        el.tts(VOICE, TAG + text, str(mp), settings=SETTINGS)
    w = OUT / f'{tag}.wav'
    run(['ffmpeg', '-y', '-i', str(mp), '-af', TRIM + ',' + FX, '-ar', '44100', '-ac', '2', '-c:a', 'pcm_s16le', str(w)])
    return w


def assemble(name, items, lufs):
    """items: (início em s ou None = logo depois, wav). Devolve os tempos de cada fala e o total."""
    seq, t, tim = [], 0.0, []
    for st, w in items:
        if st is not None and st > t:
            seq.append(sil(f'{name}_pad{len(seq)}.wav', st - t)); t = st
        d = dur(w); tim.append((round(t, 2), round(t + d, 2))); seq.append(w); t += d
    seq.append(sil(f'{name}_pad{len(seq)}.wav', 0.4)); t += 0.4
    lst = OUT / f'{name}.txt'
    lst.write_text(''.join(f"file '{p.as_posix()}'\n" for p in seq))
    run(['ffmpeg', '-y', '-f', 'concat', '-safe', '0', '-i', str(lst), '-af', f'loudnorm=I={lufs}:TP=-1:LRA=11',
         '-ar', '44100', '-c:a', 'pcm_s16le', str(OUT / f'{name}.wav')])
    return tim, round(t, 2)


def main():
    reuse = '--reuse' in sys.argv
    g = [line(f'g{i}', t, reuse) for i, t in enumerate(GLITCH, 1)]
    s2 = max(11.0, 6.0 + dur(g[0]) + 0.6)
    gt, gT = assemble('glitch', [(6.0, g[0]), (s2, g[1])], lufs=-9)
    m = [line(f'm{i}', t, reuse) for i, t in enumerate(MANTIS, 1)]
    items = [(0.3, m[0])]
    for w in m[1:]:
        items.append((None, sil(f'gap{len(items)}.wav', 1.2))); items.append((None, w))
    mt, mT = assemble('mantis', items, lufs=-14)
    mt = [x for k, x in enumerate(mt) if k % 2 == 0]
    run(['ffmpeg', '-y', '-i', str(OUT / 'glitch.wav'), '-c:a', 'libmp3lame', '-b:a', '160k', str(OUT / 'glitch_voice.mp3')])
    run(['ffmpeg', '-y', '-ss', '72', '-t', f'{mT:.2f}', '-i', str(SRC_VIDEO), '-i', str(OUT / 'mantis.wav'),
         '-map', '0:v', '-map', '1:a', '-vf', 'crop=480:256:0:39,scale=1280:682:flags=lanczos',
         '-c:v', 'libx264', '-profile:v', 'high', '-pix_fmt', 'yuv420p', '-crf', '22', '-preset', 'slow',
         '-c:a', 'aac', '-b:a', '128k', '-shortest', '-movflags', '+faststart', str(OUT / 'mantis.mp4')])
    tim = {'glitch': gt, 'glitch_total': gT, 'mantis': mt, 'mantis_total': mT}
    (OUT / 'tim.json').write_text(json.dumps(tim))
    print(json.dumps(tim))


if __name__ == '__main__':
    main()
