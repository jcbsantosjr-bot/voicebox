#!/usr/bin/env python3
"""Editor de reels Portal Wealth.

Formato: tela cheia (gancho) -> meia tela com degradê (b-roll em cima, Júlio embaixo)
-> tela cheia (CTA), com título elegante e legenda sincronizada com a fala.

Uso:
  python3 editor.py --julio gravacao.mp4 --broll ref.mp4 --broll foto.jpg \
      --titulo "O Inter não caiu por falta de *torcida*" \
      --roteiro texto_puro.txt --saida reel_final.mp4

Marque com *asteriscos* a palavra do título que sai em serifa itálica champanhe.
"""
import argparse
import difflib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata

W, H, FPS = 1080, 1920, 30
AQUI = os.path.dirname(os.path.abspath(__file__))
FONTES = os.path.join(AQUI, "fonts")

# Paleta Portal Wealth (ASS usa &HAABBGGRR)
OFF_WHITE = "&H00F4F4F4"
CHAMPANHE = "&H0098BFD9"  # #D9BF98
SOMBRA = "&H8C000000"

CTA_CHAVES = ["comenta diagnostico", "me segue", "manda esse video", "toca em saiba mais", "eu sou julio"]
IMAGENS = (".jpg", ".jpeg", ".png", ".webp")


def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode != 0:
        sys.stderr.write(r.stderr[-3000:])
        raise SystemExit(f"falhou: {' '.join(cmd[:6])}...")
    return r.stdout


def duracao(path):
    return float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path]).strip())


def norm(t):
    t = unicodedata.normalize("NFD", t.lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9%$]", "", t)


# ---------------------------------------------------------------- transcrição
def transcrever(video, modelo, roteiro, tmp):
    from faster_whisper import WhisperModel

    wav = os.path.join(tmp, "audio.wav")
    run(["ffmpeg", "-y", "-v", "error", "-i", video, "-ac", "1", "-ar", "16000", wav])
    import wave
    import numpy as np

    with wave.open(wav) as wf:
        audio = np.frombuffer(wf.readframes(wf.getnframes()), np.int16).astype(np.float32) / 32768.0
    m = WhisperModel(modelo, device="cpu", compute_type="int8")
    segs, _ = m.transcribe(
        audio, language="pt", word_timestamps=True, vad_filter=False,
        condition_on_previous_text=False,
        initial_prompt=(roteiro[:600] if roteiro else None), beam_size=5,
    )
    palavras = []
    for s in segs:
        for w in s.words:
            txt = w.word.strip()
            if txt:
                palavras.append({"t": txt, "ini": w.start, "fim": w.end})
    return palavras


def alinhar_ao_roteiro(palavras, roteiro):
    """Corrige a grafia usando o roteiro lido no teleprompter (pontuação e acentos)."""
    if not roteiro:
        return palavras
    rot = roteiro.split()
    a = [norm(p["t"]) for p in palavras]
    b = [norm(x) for x in rot]
    sm = difflib.SequenceMatcher(a=a, b=b, autojunk=False)
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal" or (op == "replace" and i2 - i1 == j2 - j1):
            for k in range(i2 - i1):
                palavras[i1 + k]["t"] = rot[j1 + k]
    return palavras


def juntar_numeros(palavras):
    """Junta tokens que o whisper separa: '2' ',5' '%' vira '2,5%'."""
    out = []
    for p in palavras:
        t = p["t"]
        if out and (re.match(r"^%[.,!?]?$", t) or (re.match(r"^[.,]\d", t) and re.search(r"\d$", out[-1]["t"]))):
            out[-1] = {**out[-1], "t": out[-1]["t"] + t.replace(".", ",", 1) if t[0] in ".," else out[-1]["t"] + t,
                       "fim": p["fim"]}
        else:
            out.append(dict(p))
    return out


def aplicar_correcoes(palavras, regras):
    """Regras 'errado => certo' casadas por palavra normalizada; mantém pontuação final e tempos."""
    for errado, certo in regras:
        alvo = [norm(x) for x in errado.split()]
        novo = certo.split()
        i = 0
        while i <= len(palavras) - len(alvo):
            if [norm(p["t"]) for p in palavras[i:i + len(alvo)]] == alvo:
                bloco = palavras[i:i + len(alvo)]
                pont = re.search(r"[.,!?:;]+$", bloco[-1]["t"])
                ini, fim = bloco[0]["ini"], bloco[-1]["fim"]
                passo = (fim - ini) / len(novo)
                subst = [{"t": w, "ini": round(ini + k * passo, 3), "fim": round(ini + (k + 1) * passo, 3)}
                         for k, w in enumerate(novo)]
                if pont and not re.search(r"[.,!?:;]$", subst[-1]["t"]):
                    subst[-1]["t"] += pont.group(0)
                palavras[i:i + len(alvo)] = subst
                i += len(novo)
            else:
                i += 1
    return palavras


def ler_regras(caminho):
    regras = []
    for linha in open(caminho, encoding="utf-8"):
        if "=>" in linha and not linha.lstrip().startswith("#"):
            e, c = linha.split("=>", 1)
            regras.append((e.strip(), c.strip()))
    return regras


# ---------------------------------------------------------------- estrutura
def frases(palavras):
    out, atual = [], []
    for p in palavras:
        atual.append(p)
        if re.search(r"[.!?]$", p["t"]):
            out.append(atual)
            atual = []
    if atual:
        out.append(atual)
    return out


def tempos(palavras, total, gancho_fim=None, cta_ini=None):
    fr = frases(palavras)
    if gancho_fim is None:
        gancho_fim = fr[0][-1]["fim"] + 0.15 if fr else 3.0
        gancho_fim = min(max(gancho_fim, 2.5), 8.0)
    if cta_ini is None:
        cta_ini = total
        for f in reversed(fr):
            txt = " ".join(norm(p["t"]) for p in f)
            txt_esp = " ".join(norm(p["t"]) for p in f)
            if any(all(k in txt_esp.split() for k in c.split()) for c in CTA_CHAVES):
                cta_ini = f[0]["ini"] - 0.1
            else:
                break
        if total - cta_ini < 1.5 or cta_ini <= gancho_fim + 2:
            cta_ini = total
    return round(gancho_fim, 2), round(cta_ini, 2)


# ---------------------------------------------------------------- legendas ASS
def ts(t):
    t = max(t, 0)
    h, r = divmod(t, 3600)
    m, s = divmod(r, 60)
    return f"{int(h)}:{int(m):02d}:{s:05.2f}"


def destaque(p, extras):
    n = norm(p)
    return bool(re.search(r"\d", p)) or n in extras


def blocos(palavras, max_pal=4, max_chars=24):
    out, atual = [], []
    for p in palavras:
        atual.append(p)
        txt = " ".join(x["t"] for x in atual)
        if len(atual) >= max_pal or len(txt) >= max_chars or re.search(r"[.!?,:;]$", p["t"]):
            out.append(atual)
            atual = []
    if atual:
        out.append(atual)
    return out


def limpar_pont(t):
    return re.sub(r"[,;:]$", "", t)


def gerar_ass(palavras, titulo, gancho_fim, cta_ini, total, extras, caminho):
    serif_ini = r"{\fnPlayfair Display\i1\b0\c" + CHAMPANHE + r"&\fs82}"
    serif_fim = r"{\fnInter SemiBold\i0\c" + OFF_WHITE + r"&\fs66}"
    linhas = []
    for b in blocos(palavras):
        ini = b[0]["ini"]
        fim = b[-1]["fim"] + 0.12
        partes = []
        for p in b:
            t = limpar_pont(p["t"])
            partes.append(serif_ini + t + serif_fim if destaque(t, extras) else t)
        linhas.append((ini, fim, " ".join(partes)))
    # sem sobreposição
    for i in range(len(linhas) - 1):
        ini, fim, txt = linhas[i]
        linhas[i] = (ini, min(fim, linhas[i + 1][0]), txt)

    tit = ""
    if titulo:
        def troca(m):
            return r"{\fnPlayfair Display\i1\b0\c" + CHAMPANHE + r"&\fs104}" + m.group(1) + r"{\fnInter Bold\i0\c" + OFF_WHITE + r"&\fs80}"
        tit = re.sub(r"\*(.+?)\*", troca, titulo).replace("\\n", r"\N")

    cab = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Legenda,Inter SemiBold,66,{OFF_WHITE},{OFF_WHITE},{SOMBRA},{SOMBRA},0,0,0,0,100,100,0,0,1,3,0,2,90,90,430,1
Style: Titulo,Inter Bold,80,{OFF_WHITE},{OFF_WHITE},{SOMBRA},{SOMBRA},0,0,0,0,100,100,-1,0,1,3,0,5,80,80,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev = []
    if tit:
        # gancho: título no alto; meia tela: título sobre a linha do degradê
        ev.append(f"Dialogue: 1,{ts(0)},{ts(gancho_fim)},Titulo,,0,0,0,,{{\\pos(540,380)\\bord9\\3a&H38&\\blur9\\fad(250,0)}}{tit}")
    for ini, fim, txt in linhas:
        # meia tela: legenda sobe para a linha do degradê, acima da cabeça do Júlio
        pos = "\\an5\\pos(540,880)" if gancho_fim <= ini < cta_ini else ""
        ev.append(f"Dialogue: 0,{ts(ini)},{ts(fim)},Legenda,,0,0,0,,{{{pos}\\bord7\\3a&H40&\\blur7\\fad(90,0)}}{txt}")
    with open(caminho, "w", encoding="utf-8") as f:
        f.write(cab + "\n".join(ev) + "\n")


# ---------------------------------------------------------------- b-roll
def faixa_broll(fontes, dur, alt, tmp, cortes=None):
    """Monta a faixa de b-roll (W x alt) com a duração exata da meia tela.
    cortes: durações de cada clipe (casadas com as frases); sem cortes, fatias iguais."""
    if not fontes:
        return None
    fatias = cortes or [dur / len(fontes)] * len(fontes)
    pedacos = []
    for i, src in enumerate(fontes):
        fatia = fatias[i]
        path, ini, fim = src, 0.0, None
        m = re.match(r"(.+)@([\d.]+)-([\d.]+)$", src)
        if m:
            path, ini, fim = m.group(1), float(m.group(2)), float(m.group(3))
        out = os.path.join(tmp, f"broll_{i}.mp4")
        vf = f"scale={W}:{alt}:force_original_aspect_ratio=increase,crop={W}:{alt},fps={FPS},setsar=1,format=yuv420p"
        if path.lower().endswith(IMAGENS):
            frames = int(fatia * FPS) + 1
            vf = (f"scale={W*2}:-2,zoompan=z='min(zoom+0.0006,1.08)':d={frames}:s={W}x{alt}:"
                  f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':fps={FPS},format=yuv420p")
            cmd = ["ffmpeg", "-y", "-v", "error", "-loop", "1", "-i", path, "-t", f"{fatia:.3f}", "-vf", vf, "-an", out]
        else:
            cmd = ["ffmpeg", "-y", "-v", "error", "-stream_loop", "-1", "-ss", str(ini), "-i", path,
                   "-t", f"{(min(fatia, fim - ini) if fim else fatia):.3f}", "-vf", vf, "-an", out]
            if fim and fim - ini < fatia:  # trecho curto: repete até preencher
                cmd = ["ffmpeg", "-y", "-v", "error", "-ss", str(ini), "-to", str(fim), "-i", path, "-vf", vf, "-an",
                       os.path.join(tmp, f"src_{i}.mp4")]
                run(cmd)
                cmd = ["ffmpeg", "-y", "-v", "error", "-stream_loop", "-1", "-i", os.path.join(tmp, f"src_{i}.mp4"),
                       "-t", f"{fatia:.3f}", "-c", "copy", out]
        run(cmd)
        pedacos.append(out)
    lista = os.path.join(tmp, "lista.txt")
    with open(lista, "w") as f:
        f.writelines(f"file '{p}'\n" for p in pedacos)
    faixa = os.path.join(tmp, "broll_faixa.mp4")
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lista,
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-r", str(FPS), faixa])
    return faixa


# ---------------------------------------------------------------- render
def render(julio, faixa, ass, gancho_fim, cta_ini, saida, desloc, alt_broll, fade_ini):
    s = int(H * desloc)
    total = duracao(julio)
    fade_ini_px = int(alt_broll * fade_ini)
    inputs = ["-i", julio]
    fc = [
        f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS},setsar=1,format=yuv420p,split[full][sh]",
        f"[sh]crop={W}:{H - s}:0:0,pad={W}:{H}:0:{s}:color=black[shift]",
        f"[full][shift]overlay=0:0:enable='between(t,{gancho_fim},{cta_ini})'[base]",
    ]
    ult = "base"
    if faixa:
        inputs += ["-i", faixa]
        fc += [
            f"color=c=black:s={W}x{alt_broll}:r={FPS},format=gray,"
            f"geq=lum='if(lt(Y,{fade_ini_px}),255,255*pow(({alt_broll}-Y)/{alt_broll - fade_ini_px},1.6))'[mask]",
            f"[1:v]format=yuv420p,setpts=PTS-STARTPTS+{gancho_fim}/TB[br]",
            f"[br][mask]alphamerge[bra]",
            f"[base][bra]overlay=0:0:enable='between(t,{gancho_fim},{cta_ini})':eof_action=pass:shortest=0[comp]",
        ]
        ult = "comp"
    assf = ass.replace(":", r"\:").replace("'", r"\'")
    fc.append(f"[{ult}]ass='{assf}':fontsdir='{FONTES}'[v]")
    cmd = ["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", ";".join(fc),
           "-map", "[v]", "-map", "0:a?", "-t", f"{total:.3f}",
           "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
           "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
           "-movflags", "+faststart", saida]
    run(cmd)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--julio", required=True, help="vídeo gravado pelo Júlio (vertical)")
    ap.add_argument("--broll", action="append", default=[], help="vídeo ou imagem de apoio; aceita arquivo@ini-fim")
    ap.add_argument("--titulo", default="", help="texto na tela; *palavra* sai em serifa itálica")
    ap.add_argument("--roteiro", help="arquivo .txt com o texto puro lido no teleprompter")
    ap.add_argument("--destaques", default="", help="palavras extras em serifa, separadas por vírgula")
    ap.add_argument("--gancho-fim", type=float, help="segundo em que termina a tela cheia inicial")
    ap.add_argument("--cta-ini", type=float, help="segundo em que volta a tela cheia do CTA")
    ap.add_argument("--desloc", type=float, default=0.30, help="quanto o Júlio desce na meia tela (fração da altura)")
    ap.add_argument("--alt-broll", type=int, default=1150, help="altura da área do b-roll em px")
    ap.add_argument("--fade-ini", type=float, default=0.62, help="onde começa o degradê dentro do b-roll (0-1)")
    ap.add_argument("--cortes", help="segundos absolutos em que cada b-roll entra, separados por vírgula (o 1º = gancho-fim)")
    ap.add_argument("--transcricao", help="json de palavras já transcritas (pula o whisper)")
    ap.add_argument("--correcoes", help="arquivo com linhas 'errado => certo' para a legenda")
    ap.add_argument("--modelo", default="small", help="modelo whisper: small, medium")
    ap.add_argument("--saida", required=True)
    a = ap.parse_args()

    roteiro = open(a.roteiro, encoding="utf-8").read().strip() if a.roteiro else ""
    extras = {norm(x) for x in a.destaques.split(",") if x.strip()}
    tmp = tempfile.mkdtemp(prefix="reel_")
    try:
        total = duracao(a.julio)
        if a.transcricao:
            palavras = json.load(open(a.transcricao, encoding="utf-8"))
            palavras = palavras.get("palavras", palavras) if isinstance(palavras, dict) else palavras
        else:
            palavras = transcrever(a.julio, a.modelo, roteiro, tmp)
        palavras = juntar_numeros(alinhar_ao_roteiro(palavras, roteiro))
        if a.correcoes:
            palavras = aplicar_correcoes(palavras, ler_regras(a.correcoes))
        gf, ci = tempos(palavras, total, a.gancho_fim, a.cta_ini)
        duracoes = None
        if a.cortes:
            marcas = [float(x) for x in a.cortes.split(",")] + [ci]
            duracoes = [marcas[k + 1] - marcas[k] for k in range(len(marcas) - 1)]
            if len(duracoes) != len(a.broll):
                raise SystemExit("--cortes precisa de um tempo por --broll")
        faixa = faixa_broll(a.broll, max(ci - gf, 0.5), a.alt_broll, tmp, duracoes) if a.broll else None
        ass = os.path.join(tmp, "legendas.ass")
        gerar_ass(palavras, a.titulo, gf, ci, total, extras, ass)
        render(a.julio, faixa, ass, gf, ci, a.saida, a.desloc, a.alt_broll, a.fade_ini)
        base = os.path.splitext(a.saida)[0]
        shutil.copy(ass, base + ".ass")
        with open(base + "_transcricao.json", "w", encoding="utf-8") as f:
            json.dump({"gancho_fim": gf, "cta_ini": ci, "palavras": palavras}, f, ensure_ascii=False, indent=1)
        print(json.dumps({"saida": a.saida, "duracao": round(total, 2), "gancho_fim": gf, "cta_ini": ci}, ensure_ascii=False))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
