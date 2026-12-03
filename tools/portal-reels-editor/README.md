# Editor de reels Portal Wealth

Formato: tela cheia no gancho, meia tela com degradê (b-roll em cima, Júlio embaixo) no desenvolvimento, tela cheia no CTA. Título com uma palavra em serifa itálica champanhe e legenda sincronizada com a fala.

## Dependências
- ffmpeg com libass
- `pip install faster-whisper numpy`
- Rede liberada para huggingface.co e us.aws.cdn.hf.co (download do modelo, uma vez). Rodar com `HF_HUB_DISABLE_XET=1`.

## Uso
```
HF_HUB_DISABLE_XET=1 python3 editor.py \
  --julio "REEL 4 - INTER.mp4" \
  --broll "REEL 4 - broll 1.mp4" --broll "REEL 4 - broll 2.jpg" \
  --titulo "O Inter não caiu por falta de *torcida*" \
  --roteiro reel4.txt \
  --saida "REEL 4 - INTER - EDITADO.mp4"
```
- `--roteiro`: texto puro lido no teleprompter. Corrige grafia e pontuação da legenda.
- `--destaques`: palavras extras em serifa (números já saem destacados).
- `--gancho-fim` e `--cta-ini`: força os cortes; sem eles, o gancho vai até o fim da primeira frase e o CTA começa na frase com "comenta", "me segue", "manda esse vídeo" ou "eu sou Julio".
- `--desloc`: quanto o Júlio desce na meia tela (padrão 0.30 da altura).
- `broll.mp4@3-9`: usa só do segundo 3 ao 9 do arquivo.
