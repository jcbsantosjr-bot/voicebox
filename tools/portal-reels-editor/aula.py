#!/usr/bin/env python3
"""Modo aula: lousa de números ATRÁS do Júlio (recorte de pessoa), legenda embaixo.

Uso:
  python3 aula.py --julio bruto.mp4 --lousa lousa.json --saida out.mp4 \
      [--transcricao bruto.json] [--correcoes regras.txt] [--destaques 'a,b']

lousa.json:
{
  "titulo": "As contas que faltaram",
  "ini": 3.0,              # opcional: quando a lousa aparece (padrão: 0,6 s antes do 1º item)
  "fim": 38.0,             # opcional: quando some (padrão: fim do vídeo)
  "itens": [
    {"texto": "R$ 30.000 x 200 = R$ 6.000.000", "em": "duzentos"},
    {"texto": "R$ 20.000 x 6 = R$ 120.000", "t": 14.2}
  ]
}
"em": palavra falada que dispara o item (procurada na transcrição, em ordem).
"t": segundo exato. O trecho depois do "=" sai em champanhe.
"""
import argparse, json, os, subprocess, sys, tempfile
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import editor  # noqa: E402

W, H, FPS = editor.W, editor.H, editor.FPS
MODELO = os.environ.get("SEG_MODEL", os.path.join(os.path.dirname(os.path.abspath(__file__)), "modelos", "selfie_multiclass.tflite"))
FONTE_ITEM = "/usr/share/fonts/opentype/inter/InterDisplay-Black.otf"
CHAMP = (217, 191, 152)
BRANCO = (244, 244, 244)


def achar_fonte_titulo():
    for raiz in (editor.FONTES, "/usr/share/fonts"):
        for d, _, fs in os.walk(raiz):
            for f in fs:
                if "playfair" in f.lower() and "italic" in f.lower() and f.endswith((".ttf", ".otf")) and "ext" not in f:
                    return os.path.join(d, f)
    return FONTE_ITEM


def camada_texto(desenho):
    """desenho(draw) -> RGBA float [0..1] com sombra suave."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    desenho(ImageDraw.Draw(img))
    a = img.split()[3]
    sombra = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sombra.putalpha(a.filter(ImageFilter.GaussianBlur(10)).point(lambda v: int(v * 0.75)))
    base = Image.alpha_composite(sombra, img)
    return np.asarray(base).astype(np.float32) / 255.0


def montar_camadas(lousa):
    f_tit = ImageFont.truetype(achar_fonte_titulo(), 100)
    f_item = ImageFont.truetype(FONTE_ITEM, 76)
    camadas = []
    y0, passo, x0 = 330, 112, 70
    n = len(lousa["itens"])
    # faixa escura atrás da lousa (fica atrás do Júlio também): dá leitura em fundo claro
    fim_faixa = y0 + n * passo + 140
    grad = np.zeros((H, W, 4), np.float32)
    alfa = np.clip(1 - (np.arange(H) - (fim_faixa - 220)) / 220.0, 0, 1) * 0.55
    grad[..., 3] = alfa[:, None]
    camadas.append(grad)
    tit = lousa.get("titulo", "")
    if tit:
        def d(dr):
            w = dr.textlength(tit, font=f_tit)
            dr.text(((W - w) / 2, 170), tit, font=f_tit, fill=CHAMP + (255,))
        camadas.append(camada_texto(d))
    for i, it in enumerate(lousa["itens"]):
        txt = f"{i + 1}. {it['texto']}"
        antes, sep, depois = txt.partition("=")
        def d(dr, antes=antes, sep=sep, depois=depois, y=y0 + i * passo):
            f = f_item
            while dr.textlength(antes + sep + depois, font=f) > W - 2 * x0 and f.size > 40:
                f = ImageFont.truetype(FONTE_ITEM, f.size - 2)
            dr.text((x0, y), antes + sep, font=f, fill=BRANCO + (255,))
            if depois:
                dr.text((x0 + dr.textlength(antes + sep, font=f), y), depois, font=f, fill=CHAMP + (255,))
        camadas.append(camada_texto(d))
    return camadas


def tempos_itens(lousa, palavras):
    ts, k = [], 0
    for it in lousa["itens"]:
        if "t" in it:
            ts.append(float(it["t"]))
            continue
        alvo = editor.norm(it["em"])
        achou = None
        for j in range(k, len(palavras)):
            if alvo in editor.norm(palavras[j]["t"]):
                achou, k = palavras[j]["ini"], j + 1
                break
        if achou is None:
            sys.exit(f"gatilho '{it['em']}' não encontrado na transcrição")
        ts.append(achou)
    return ts


def segmentador():
    from mediapipe.tasks.python import vision, BaseOptions
    import mediapipe as mp
    op = vision.ImageSegmenterOptions(base_options=BaseOptions(model_asset_path=MODELO),
                                      running_mode=vision.RunningMode.VIDEO,
                                      output_confidence_masks=True, output_category_mask=False)
    seg = vision.ImageSegmenter.create_from_options(op)

    def mascara(rgb, ms):
        r = seg.segment_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb), ms)
        fundo = np.squeeze(np.asarray(r.confidence_masks[0].numpy_view(), dtype=np.float32))
        m = 1.0 - fundo
        m = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR)
                       .filter(ImageFilter.GaussianBlur(3))).astype(np.float32) / 255.0
        return np.clip((m - 0.25) / 0.5, 0, 1)
    return mascara


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--julio", required=True)
    ap.add_argument("--lousa", required=True)
    ap.add_argument("--saida", required=True)
    ap.add_argument("--transcricao")
    ap.add_argument("--correcoes")
    ap.add_argument("--destaques", default="")
    a = ap.parse_args()

    tmp = tempfile.mkdtemp()
    if a.transcricao and os.path.exists(a.transcricao):
        palavras = json.load(open(a.transcricao))
    else:
        palavras = editor.transcrever(a.julio, "small", "", tmp)
        if a.transcricao:
            json.dump(palavras, open(a.transcricao, "w"), ensure_ascii=False)
    palavras = editor.juntar_numeros(palavras)
    if a.correcoes:
        palavras = editor.aplicar_correcoes(palavras, editor.ler_regras(a.correcoes))

    lousa = json.load(open(a.lousa))
    total = editor.duracao(a.julio)
    t_it = tempos_itens(lousa, palavras)
    ini = float(lousa.get("ini", max(0.0, t_it[0] - 0.6)))
    fim = float(lousa.get("fim", total + 1))
    inicios = [ini] + ([ini] if lousa.get("titulo") else []) + t_it
    camadas = montar_camadas(lousa)

    extras = {editor.norm(x) for x in a.destaques.split(",") if x.strip()}
    ass = os.path.join(tmp, "leg.ass")
    editor.gerar_ass(palavras, "", total + 1, total + 1, total, extras, ass)

    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", a.julio, "-vf",
                            f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS}",
                            "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                            "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", a.julio,
                            "-map", "0:v", "-map", "1:a?", "-vf", f"ass='{ass}':fontsdir='{editor.FONTES}'",
                            "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-c:v", "libx264", "-preset", "medium",
                            "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                            "-movflags", "+faststart", "-shortest", a.saida], stdin=subprocess.PIPE)
    mascara = segmentador()
    tam = W * H * 3
    n, ema = 0, None
    while True:
        buf = dec.stdout.read(tam)
        if len(buf) < tam:
            break
        t = n / FPS
        rgb = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
        vis = [(c, min(1.0, (t - s) / 0.25)) for c, s in zip(camadas, inicios) if ini <= t < fim and t >= s]
        if vis:
            m = mascara(rgb, int(t * 1000))
            ema = m if ema is None else 0.55 * m + 0.45 * ema
            out = rgb.astype(np.float32) / 255.0
            for c, v in vis:
                al = c[..., 3:4] * v * (1.0 - ema[..., None])
                out = out * (1 - al) + c[..., :3] * al
            rgb = (out * 255).astype(np.uint8)
        else:
            ema = None
        enc.stdin.write(rgb.tobytes())
        n += 1
    enc.stdin.close()
    enc.wait()
    dec.wait()
    print(f"ok {a.saida} ({n} quadros)")


if __name__ == "__main__":
    main()
