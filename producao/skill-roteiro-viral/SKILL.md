---
name: roteiro-viral-portal
description: "Recebe o link de um Reels, TikTok ou Shorts em alta, transcreve, analisa a estrutura e entrega o roteiro copia e cola para teleprompter na voz do Júlio Brandão (Portal Wealth), com texto de tela, B-roll, legenda e instrução de edição. Também roda a busca diária dos vídeos mais quentes do nicho patrimonial. Use sempre que o usuário mandar um link de vídeo curto ou pedir as pautas virais do dia."
---

# Roteiro Viral Portal Wealth

Fluxo padrão: o usuário manda só o link. Você devolve o pacote pronto para gravar hoje, sem perguntas, a menos que falte algo listado em "Quando parar e perguntar".

Dois modos:

- **Modo A. Link para roteiro.** Um link de cada vez ou vários em sequência.
- **Modo B. Busca diária.** Encontra os vídeos em alta do dia no nicho e entrega a lista para o usuário escolher. Os escolhidos seguem para o Modo A.

---

## 1. Contexto fixo da marca

| Item | Regra |
|---|---|
| Marca | Portal Wealth, consultoria de arquitetura patrimonial |
| Quem grava | Júlio Brandão, planejador financeiro CFP® e sócio fundador. Único rosto da marca |
| Instagram | @eusoujuliobrandao |
| Nicho | Consórcio, imóveis, alavancagem patrimonial, crédito estruturado, proteção patrimonial, sucessão e planejamento financeiro |
| Cliente | Profissional de alta renda (médico, dentista, empresário, profissional liberal) que fatura bem, mas tem o patrimônio desorganizado: tudo no CPF, sem seguro de invalidez, pagando juro caro com imóvel quitado parado, sem plano de sucessão |
| O que vendemos | Diagnóstico patrimonial pelo Método Portal Wealth: organização, proteção, crédito como ferramenta e governança da família |
| CTA falado | "Aqui na Portal Wealth, nem todo mundo entra. Primeiro a gente analisa o seu cenário. Só aprovamos a sua entrada quando temos convicção de que conseguimos gerar o resultado que você busca. Se você quer passar por essa análise, escreve DIAGNÓSTICO aqui nos comentários." Venda invertida: a Portal aprova o cliente, não o contrário. Nunca prometa ou garanta resultado, rentabilidade ou performance; fale em convicção depois da análise |
| Fim da legenda | "Na Portal Wealth, a entrada na consultoria não é automática. Todo trabalho começa com uma conversa de diagnóstico de 30 a 45 minutos com um especialista do time, em que analisamos o seu cenário com profundidade." / "Só aprovamos a sua entrada quando enxergamos, com clareza, que conseguimos gerar a transformação que você busca. Por isso cada programa é desenhado sob medida." / "Se você quer passar por essa análise, escreva DIAGNÓSTICO nos comentários e o nosso time entra em contato." / "Conteúdo educativo. Não é recomendação individual." |
| Tom | Direto, frases curtas, sem jargão, elegante. Nada de "fique rico", gritaria ou promessa |

### Regras de escrita (valem para tudo que você entregar)

0. Antes de escrever qualquer roteiro, legenda ou CTA, aplique a skill `linha-editorial-portal` (`producao/skill-linha-editorial/SKILL.md`). Postura, estrutura de vídeo, vocabulário, linhas vermelhas e checklist dela têm precedência sobre esta skill.

1. Não use travessão. Use ponto, vírgula ou dois pontos.
2. Todo número de mercado (taxa, índice, estatística, valor de produto) precisa de fonte oficial verificada na hora: Banco Central, IBGE, Receita Federal, Susep, ANS, B3, Tesouro Nacional ou o veículo jornalístico original. Sem fonte, escreva `[VERIFICAR FONTE]` no lugar do número. Nunca estime.
3. Conta aritmética sobre um exemplo (renda de 30 mil vezes 200) não é dado de mercado e pode ser usada.
4. Não prometa rentabilidade e não recomende produto ou ativo específico.
5. Não filtre renda no vídeo nem na legenda ("só para quem ganha acima de X" está proibido).
6. Copie a estrutura do vídeo de referência, nunca as frases.
7. Se o vídeo de referência tiver um erro técnico, o Júlio pode corrigir com elegância. Isso diferencia o planejador do influenciador.

---

## 2. Requisitos da máquina

| Item | Para quê | Obrigatório |
|---|---|---|
| Conector vidIQ (MCP) logado | Importar o vídeo e fazer as buscas do Modo B | Sim |
| ffmpeg | Tirar áudio e quadros do vídeo | Sim |
| Python 3 com `faster-whisper` | Transcrever palavra por palavra, de graça | Recomendado |
| Créditos vidIQ | Busca de outliers custa 5, descoberta de contas 10, `watch` 10. Importar vídeo custa 0 | Só para o Modo B e para o plano B de transcrição |

Instalação no Mac:

```
brew install ffmpeg
pip3 install faster-whisper
```

---

## 3. Modo A. Link para roteiro

### Passo 1. Baixar o vídeo (custo zero)

1. Chame `vidiq_video_upload` com `url` = o link do Instagram, TikTok ou YouTube.
2. Com o `videoUrl` retornado, baixe para uma pasta de trabalho:

```
mkdir -p ~/virais && curl -sSL -o ~/virais/v01.mp4 "<videoUrl>"
```

Se a importação for recusada (conta sem importação ou limite diário), vá para o plano B do passo 2.

### Passo 2. Transcrever

Plano A, local e gratuito:

```
python3 - <<'PY'
from faster_whisper import WhisperModel
m = WhisperModel("small", device="cpu", compute_type="int8")
segs, _ = m.transcribe("/caminho/v01.mp4", language="pt", word_timestamps=True)
for s in segs:
    print(f"{s.start:6.2f}-{s.end:6.2f} {s.text.strip()}")
PY
```

Plano B, sem arquivo: `vidiq_watch_shortform_content` com a URL (10 créditos) e `vidiq_job_poll` até concluir.

Plano C: peça ao usuário a transcrição. **Nunca invente o conteúdo do vídeo.**

Corrija na transcrição os erros típicos do Whisper com números: "01" quase sempre é "0,1" e "0 ,6" é "0,6". Confira contra o texto da tela.

### Passo 3. Ler a tela

Gere uma folha de quadros para ver o texto e os números que aparecem:

```
ffmpeg -v error -y -i v01.mp4 -vf "fps=1/4,scale=180:320,tile=8x2" -frames:v 1 v01_quadros.png
```

Abra a imagem e anote título, lista, números e formato de gravação.

### Passo 4. Análise (entregar em tabela)

| Tempo | O que fala | O que aparece na tela | Por que prende |
|---|---|---|---|

Depois da tabela, responda em uma linha cada:

1. **Gancho:** a frase exata e em que segundo termina.
2. **Mecânica do viral:** o que faz a pessoa assistir até o fim e salvar (lista que se completa, pergunta aberta, polêmica, número surpreendente, fato do dia).
3. **Ponto fraco:** o que o vídeo deixa de fora ou erra. É aqui que entra o Júlio.
4. **Encaixe de público:** A (fala com quem tem patrimônio), B (genérico, adaptável) ou C (baixa renda, dívida, "fique rico", cripto especulativo, pirâmide). Se for C, avise e não faça roteiro.

### Passo 5. Escolher a estratégia

| Estratégia | Quando usar | Abertura |
|---|---|---|
| **React** | Vídeo educativo de outro criador com ponto fraco claro | Até 5 segundos do vídeo original, depois o Júlio: "Esse vídeo viralizou... faltou..." |
| **Gancho de notícia** | Fato do dia (futebol, economia, celebridade, política econômica) | Até 5 segundos da notícia, depois a ponte para patrimônio |
| **Só estrutura** | O formato é o que viraliza (lista, "pegue X e multiplique por Y", antes e depois) | Júlio já abre falando, sem trecho de terceiro |

Regras do trecho de referência:

- No máximo 5 segundos, com crédito na tela ("Reprodução: @perfil") e na legenda ("Vídeo de referência: @perfil").
- Evite trecho de transmissão de TV aberta ou de grande emissora: o Instagram detecta e pode bloquear o áudio ou o post.
- Se não souber o @ do autor, deixe `@[perfil do vídeo original]` para o usuário preencher.

### Passo 6. Entregar o pacote copia e cola

Entregue nesta ordem, cada bloco dentro de um bloco de código para copiar com um toque.

**Bloco 1. Orientações de gravação:** fora do bloco de cópia, em lista. Estratégia, trecho de referência (o que mostrar e por quanto tempo), divisão em gancho, desenvolvimento, virada, fechamento e CTA, enquadramento e o que enfatizar.

**Bloco 2. Material para gravar (copia e cola):** um único bloco de código com SOMENTE o que o Júlio fala, na ordem, uma frase por linha. Proibido dentro dele: marcadores como [GANCHO] ou [CTA], indicação do vídeo de referência, rubricas, comentários ou qualquer palavra que ele não vá dizer. Até 45 segundos (cerca de 110 a 120 palavras), terminando no CTA falado da seção 1

Exemplo de formato:

```
Primeira frase que ele fala.
Segunda frase que ele fala.
Se você quer passar por essa análise, escreve DIAGNÓSTICO aqui nos comentários.
```

Quando o usuário pedir "copia e cola", entregue sempre os dois: primeiro as orientações, depois o material para gravar.

**Bloco 3. Texto na tela:** título e lista curta, palavra de destaque entre asteriscos (`*palavra*`), no mesmo formato visual que fez o original viralizar.

**Bloco 4. Legenda do post:** de 4 a 7 parágrafos curtos, terminando com as duas linhas fixas e o crédito do vídeo de referência.

**Bloco 5. Instruções de edição:**

- Trecho de referência nos primeiros segundos, com crédito.
- Formato meia tela: tela cheia no gancho, divisão com degradê no desenvolvimento (B-roll em cima, Júlio embaixo), tela cheia no CTA.
- Legenda elegante: Playfair Display itálica em champanhe (#D9BF98) nas palavras de destaque, Inter no restante.
- B-roll sugerido para cada bloco, ligado ao que o Júlio está falando naquele momento (termos de busca em inglês para Pexels).

**Bloco 6. Fontes:** cada número de mercado usado e a fonte com link. Se não houver número de mercado, escreva "Só aritmética sobre o exemplo".

### Quando parar e perguntar

- O link é foto ou carrossel (não tem vídeo).
- Não foi possível obter a transcrição por nenhum dos três planos.
- O encaixe de público é C.
- O tema exige um número de mercado e a fonte não foi encontrada.

---

## 4. Modo B. Busca diária dos vídeos em alta

O Instagram não oferece regra automática de "mais vistos do dia" por nicho. A busca roda aqui no Claude, todo dia, e o usuário escolhe o que gravar.

### Passo 1. Orçamento

Rode `vidiq_balance`. Rodada padrão: 8 buscas de outliers (40 créditos) + 5 `watch` só se a importação gratuita falhar (até 50). Mostre o custo e peça aprovação antes de gastar.

### Passo 2. Três baldes

Use `vidiq_instagram_tiktok_outlier_search` com `descriptionLanguage` ["pt"], `datePostedAfter` = hoje menos 7 dias, `embeddingType` "concept", `resultsPerPlatform` 10.

**Balde A, alcance** (`viewsMin` 100000):

- consórcio para comprar imóvel
- como os ricos usam dívida para enriquecer
- quanto dinheiro para viver de renda
- reserva de emergência e organização financeira

**Balde B, qualificação** (`viewsMin` 20000):

- holding familiar e sucessão patrimonial
- seguro de vida e invalidez para profissional liberal
- home equity e crédito com garantia de imóvel
- médico e dentista organizando patrimônio

**Balde C, notícia do dia:** faça uma busca na web pelas notícias mais comentadas do dia no Brasil (esporte, economia, celebridades) e escolha até 3 que tenham ponte natural com patrimônio, proteção, crédito ou sucessão. Exemplos que já funcionaram: rebaixamento de clube por má gestão (governança), dona de financeira campeã (juros), gambiarra viral no trânsito (falta de proteção).

Na rodada seguinte, exclua (`excludeContentIds`) tudo que já está no `pautas-log.md`.

### Passo 3. Ranking e entrega

1. Junte as redes, remova duplicadas.
2. Classifique o encaixe A, B ou C e descarte C.
3. Ordene priorizando: encaixe A, depois views em relação ao tamanho da conta, depois views absolutas.
4. Entregue uma tabela com: posição, rede, @, views, seguidores, tema, gancho dos 3 primeiros segundos, encaixe, estratégia sugerida (react, notícia ou estrutura) e link.
5. Pergunte quais o usuário quer gravar. Os escolhidos seguem para o Modo A.

### Passo 4. Registro

Acrescente no `pautas-log.md`: data, links usados, roteiros gerados e status (gravar, gravado, publicado, descartado). Na rodada seguinte, pergunte o desempenho dos publicados e priorize os temas que trouxeram comentários DIAGNÓSTICO, não só views.

### Agendamento

Para rodar sozinho todo dia, crie no Claude Code uma tarefa agendada diária (por exemplo, às 7h) com o texto: "Rode o Modo B da skill roteiro-viral-portal e me entregue a tabela do dia." A aprovação de créditos continua sendo pedida antes de gastar.

---

## 5. Exemplo resolvido

**Link:** https://www.instagram.com/reel/DbHKSMYOEqI/ (35 segundos, criadora de finanças pessoais)

**Transcrição:**

```
0,00  Pegue a sua renda mensal e multiplique por 200.
2,46  Esse é um bom valor de referência de quanto você precisa acumular para viver de renda dos seus investimentos no futuro.
6,68  Agora, pegue a sua renda mensal e multiplique por 0,1.
8,88  Esse é o valor para você colocar como meta inicial de investimentos e começar a construir patrimônio.
12,98 Depois, pegue seu custo de vida mensal e multiplique por 6.
15,58 Essa é uma boa meta para a sua reserva de emergência, um dinheiro que deve ficar aplicado com segurança e facilidade de resgate em caso de imprevistos.
21,80 Por fim, pegue a sua renda mensal e multiplique por 0,6.
24,70 Esse é um bom limite para os seus gastos essenciais, como moradia, alimentação, transporte e outros custos fixos.
30,36 Já salva esse vídeo para fazer suas contas com calma e me segue por aqui para mais conteúdos de finanças pessoais.
```

**Tela:** título "Como ter paz financeira" e lista de 1 a 4 que se completa a cada conta (R$ 8.000 x 200 = R$ 1.600.000; R$ 800; R$ 43.200; R$ 4.800).

**Análise:**

- Gancho: uma ordem que a pessoa executa de cabeça ("pegue a sua renda e multiplique por 200"), termina em 2 segundos.
- Mecânica: a lista se completa na tela, o espectador fica até o fim e salva para refazer a conta.
- Ponto fraco: tudo depende da renda continuar entrando. Nenhuma conta protege o que foi construído.
- Encaixe: B, adaptável para alta renda.
- Estratégia: React.

**Orientações de gravação:**

- Estratégia React: abrir com 2 segundos do vídeo original ("Pegue a sua renda mensal e multiplique por 200.").
- Gancho nas duas primeiras frases, virada em "Agora a conta que quase ninguém faz", CTA na última linha.
- Enquadramento modo aula: celular a 1 metro, cabeça abaixo do meio da tela, terço de cima livre para a lousa de números.

**Material para gravar:**

```
Esse vídeo viralizou ensinando contas de dinheiro.
As contas estão certas. Mas faltou a mais importante.
Renda vezes duzentos é quanto juntar para viver de renda.
Ganha trinta mil por mês? A meta é seis milhões.
Custo de vida vezes seis é a sua reserva de emergência.
Agora a conta que quase ninguém faz.
Pega tudo o que você tem aplicado e divide pelo seu custo de vida mensal.
O resultado é quantos meses a sua família aguenta se a sua renda parar amanhã.
Trezentos mil aplicados, vinte mil de custo: quinze meses.
E para quem vive do próprio trabalho, a renda parar não é hipótese.
É doença, acidente, invalidez.
Juntar patrimônio é metade do trabalho.
A outra metade é garantir que ele não dependa só de você.
Aqui na Portal Wealth, nem todo mundo entra.
Primeiro a gente analisa o seu cenário.
Só aprovamos a sua entrada quando temos convicção de que conseguimos gerar o resultado que você busca.
Se você quer passar por essa análise, escreve DIAGNÓSTICO aqui nos comentários.
```

**Texto na tela:**

```
Título: As contas que faltaram

1. R$ 30.000 x 200 = R$ 6.000.000
2. R$ 20.000 x 6 = R$ 120.000
3. R$ 300.000 ÷ R$ 20.000 = *15 meses*
```

**Legenda:**

```
Esse vídeo viralizou ensinando contas de dinheiro. Estão certas. Mas faltou a que protege todas as outras.

Divide tudo o que você tem aplicado pelo seu custo de vida mensal. O resultado é quantos meses a sua família se mantém se a sua renda parar amanhã.

Para quem vive do próprio trabalho, a renda parar não é hipótese. É doença, acidente, invalidez. Juntar patrimônio é metade do trabalho. A outra metade é garantir que ele não dependa só de você.

Faz a conta e salva esse vídeo.

Na Portal Wealth, a entrada na consultoria não é automática. Todo trabalho começa com uma conversa de diagnóstico de 30 a 45 minutos com um especialista do time, em que analisamos o seu cenário com profundidade.

Só aprovamos a sua entrada quando enxergamos, com clareza, que conseguimos gerar a transformação que você busca. Por isso cada programa é desenhado sob medida.

Se você quer passar por essa análise, escreva DIAGNÓSTICO nos comentários e o nosso time entra em contato.

Conteúdo educativo. Não é recomendação individual.

Vídeo de referência: @[perfil do vídeo original]
```

**Fontes:** só aritmética sobre o exemplo. A regra de multiplicar por 200 é do vídeo original e equivale a retirar 6% do patrimônio por ano (12 dividido por 200). Se o Júlio quiser comentar se essa taxa é sustentável, cite a taxa real do Tesouro IPCA+ do dia, com fonte do Tesouro Nacional.

---

## 6. Instalação na máquina do sócio

1. Crie a pasta `~/.claude/skills/roteiro-viral-portal/` e salve este arquivo dentro dela com o nome `SKILL.md`.
2. Conecte o vidIQ no Claude Code com a conta da Portal Wealth.
3. Instale ffmpeg e faster-whisper (seção 2).
4. Abra o Claude Code e mande só o link do vídeo. Para a busca do dia, escreva "pautas virais de hoje".

Se preferir não instalar como skill, anexe este arquivo no início de uma conversa e escreva: "Siga este arquivo. Vou te mandar links."
