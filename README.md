# Video-Downloader

Programa com interface gráfica para baixar vídeos do YouTube (até 1080p) e gerar cortes com nome a partir do vídeo baixado, prontos para enviar no WhatsApp.

## Funcionalidades

- Download em até 1080p, preferindo H.264 (abre em qualquer player e no celular)
- **Player para marcar cortes**: assista em 1x a 4x (com botão de **mudo**, atalho `S`), clique em *Marcar início* e *Fechar corte* e o corte entra na lista (requer o [VLC](https://www.videolan.org/) de 64 bits)
- **Música de fundo**: baixe só o áudio (MP3, ~5 MB) e use como fundo dos cortes, misturada à voz ou no lugar do áudio original. Dá para escolher **várias músicas**: elas tocam em sequência, com transição suave, e a lista recomeça se o vídeo for mais longo
- **Playlist contínua entre os cortes**: ao gerar vários cortes com várias músicas, o corte 1 usa o começo da playlist, o 2 continua de onde o 1 parou, e assim por diante (recomeça na 1ª música quando acaba). Dá para desligar em *Áudio do corte*
- **Montagem**: junta os cortes num vídeo só, na ordem que você escolher (▲ ▼), com transição (corte seco ou fade) e a música por cima. Pode juntar os tempos da lista **ou cortes que você já gerou** (arquivos prontos, mesmo de aulas diferentes). Aceita **vinheta de abertura e de encerramento** (imagem ou vídeo, como o logo do grupo)
- **Cortes automáticos**: o botão *✨ Cortes automáticos…* cria a lista sozinho, dividindo o vídeo em **partes iguais** (30 s a 10 min) ou escolhendo os **momentos mais fortes** do áudio (palmas, berimbau, a roda esquentando). Você confere a lista antes de gerar
- **Atualizar o yt-dlp pelo programa**: na página Baixar, a linha de baixo mostra a versão do yt-dlp e avisa quando há uma nova. O botão **Atualizar** baixa a versão oficial do GitHub (conferindo o hash SHA-256) para a pasta `Atualizações/`, sem recompilar o .exe. Para voltar à versão original, apague essa pasta
- **Dividir para o WhatsApp**: em *Cortes automáticos → Dividir (WhatsApp)* o vídeo é cortado em partes do tamanho que você escolher (padrão 180 MB), sem recodificar: rápido e sem perder qualidade. Deixe em *Automático* ou escolha a quantidade de partes
- **Formato vertical 9:16 (Shorts, Reels, Status)**: em *Saída → Formato* os vídeos saem em 1080×1920, com o vídeo no meio e o fundo desfocado, ou preenchendo a tela e cortando as laterais. O YouTube só põe nos Shorts vídeos verticais de até 3 minutos
- **Converter vídeos**: a página *Converter* transforma vídeos do PC (ou cortes já gerados) em outro formato, por exemplo vertical 9:16 para Shorts, vários ao mesmo tempo, com cancelar e retomada. Os arquivos novos vão para `Cortes/Convertidos/` e os originais não são alterados
- **Títulos de vídeo**: a página *Títulos* sorteia de 5 a 20 títulos com emoji para vídeos de roda de capoeira ou de samba: um modo para você jogando (com o nome do parceiro) e outro para outras pessoas jogando. Basta preencher os nomes e a data, e há botão para copiar cada título (ou todos). O contador avisa se passar de 100 caracteres, o limite do YouTube
- **Postar no YouTube**: a página *Postar* envia os vídeos de uma pasta para o YouTube Studio, cada um com o título correspondente (vindo da página *Títulos*, botão "Usar na postagem"), com agendamento automático (ex.: 3 por dia a partir de uma data, em horários diferentes). Usa um Chrome próprio do programa (login do Google feito uma vez, guardado em `Perfil do YouTube/`) e manda o vídeo para a Lixeira depois de postado. Requer `playwright` e o Google Chrome instalados
- **Cancelar a geração**: enquanto gera, o botão vira **✕ CANCELAR**. Os cortes que já ficaram prontos continuam na pasta e, ao gerar de novo, só faltam os restantes
- **Projeto salvo sozinho**: os cortes da lista, o vídeo, as músicas, a logo e as opções são gravados automaticamente em `Projeto salvo.json`. Ao fechar e abrir o programa, tudo volta ao abrir a página Editar
- **Lote rápido e à prova de queda**: gera até 4 cortes ao mesmo tempo e, se o lote parar no meio (erro, queda de energia), é só clicar em Gerar de novo: os cortes já prontos com as mesmas opções são pulados e só faltam os restantes. Mudou a música ou a logo? Os cortes são refeitos
- **Logo em cada corte** (opcional): ligue *Colocar em cada corte gerado* no card de vinhetas e todo corte ganha a abertura no início e o encerramento no fim
- **Biblioteca**: vídeos, músicas e cortes com o tamanho de cada um; abrir, editar e apagar (vai para a Lixeira)
- **Durações na tela**: cada corte e cada música mostram a própria duração; a montagem mostra o total ("Montagem: 9 min 23 s") e a lista de músicas diz se a trilha cobre o vídeo ou quantas vezes ela repete
- Vários cortes de uma vez; cada um nasce com um nome padrão (*Corte 1*, *Corte 2*…) que você pode trocar
- Corte exato no segundo pedido, com barra de progresso
- Visual moderno (tema escuro, [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter))
- **Avisos no canto da janela** (verde, amarelo, vermelho) que somem sozinhos, no lugar de caixas que travam a tela; os erros ficam até você fechar e têm botão *Detalhes*
- Opção **Caber no WhatsApp**: comprime cortes longos para ficarem abaixo de 180 MB
- Opção **Equilibrar volume do áudio**: aumenta falas baixas sem estourar o som alto
- Organização automática: `Vídeos/` para os downloads e `Cortes/<nome do vídeo>/` para os cortes
- Aviso quando os cookies do YouTube vencem

## Requisitos

- [Python 3.10+](https://www.python.org/downloads/) (com tkinter, que já vem no instalador do Windows)
- [FFmpeg](https://ffmpeg.org/) no PATH
- [Node.js](https://nodejs.org/) — o YouTube exige um runtime JavaScript para liberar os vídeos

No Windows, FFmpeg e Node.js podem ser instalados com:

```bash
winget install Gyan.FFmpeg
winget install OpenJS.NodeJS.LTS
winget install --id VideoLAN.VLC -e --architecture x64
```

## Instalação

```bash
git clone https://github.com/GleidsonVian/Video-Downloader.git
cd Video-Downloader
python -m pip install -r requirements.txt
```

## Executável (.exe)

Para usar sem abrir terminal ou VS Code, dê dois cliques em **`build.bat`**. Ele atualiza o yt-dlp e gera o `Downloader Pro.exe` nesta pasta (leva uns 3 minutos).

- O `.exe` precisa ficar **nesta pasta**: é ao lado dele que ficam `Vídeos/`, `Cortes/` e o arquivo de cookies
- FFmpeg e Node.js continuam sendo necessários (veja Requisitos)
- O yt-dlp vai **dentro** do `.exe`. Quando o YouTube mudar algo e os downloads pararem de funcionar, rode o `build.bat` de novo para gerar um `.exe` atualizado

## Cookies do YouTube

Sem login, o YouTube costuma bloquear downloads com o erro *"Sign in to confirm you're not a bot"*. Para resolver:

1. Instale a extensão **Get cookies.txt LOCALLY** ([Chrome Web Store](https://chromewebstore.google.com/detail/get-cookiestxt-locally/cclelndahbckbenkjhflpdbgdldlbecc)) e permita o uso dela na janela anônima
2. Abra uma janela anônima, faça login no YouTube e acesse `youtube.com/robots.txt`
3. Clique na extensão → **Export**
4. Feche a janela anônima
5. Coloque o arquivo exportado (terminado em `cookies.txt`) na pasta do programa

> ⚠️ O arquivo de cookies dá acesso à sua conta do Google. Não compartilhe. Ele já está no `.gitignore` para não ir para o GitHub.

Se o Firefox estiver instalado e logado no YouTube, o programa usa os cookies dele automaticamente, sem precisar do arquivo.

## Uso

A janela tem um **menu lateral** com seis páginas: **Baixar**, **Editar**, **Biblioteca**, **Converter**, **Títulos** e **Postar** (atalhos `Ctrl+1` a `Ctrl+6`). O vídeo baixado já fica carregado no editor, e o menu mostra qual vídeo está aberto.

```bash
python main.py
```

**Janela principal** (baixar):
1. Cole o link e clique em **Baixar vídeo** (vai para `Vídeos/`) ou **Só áudio (MP3)** (vai para `Músicas/`)
2. Clique em **Editar vídeo** para abrir o editor. Ele usa o último vídeo baixado, e nada abre sozinho
3. **Biblioteca** mostra tudo o que já foi baixado e gerado

**Editor** (cortes e música):
1. Preencha início e fim (minutos:segundos, ex: `15:05`), ou use **Assistir e marcar cortes** para marcar assistindo (velocidade de 1x a 4x). O nome vem pronto (*Corte 1*…) e pode ser trocado
2. Use **+ Adicionar corte** (ou Enter no campo do nome) para mais cortes, e ▲ ▼ para mudar a ordem
3. Em **Áudio do corte**, escolha: *Original*, *Música de fundo* (a música baixinha sob a voz, com volume e ponto de início ajustáveis) ou *Trocar pela música* (o volume também vale aqui). Clique em **+ Adicionar músicas…**, marque quantas quiser e ajuste a ordem com ▲ ▼: elas tocam uma depois da outra, com uma transição de 2 s, e a lista volta ao começo se o vídeo for mais longo que ela. O "começar em" vale só para a primeira música
4. Para um vídeo só, ligue **Juntar os cortes num vídeo só**, escolha o nome e a transição, e a fonte:
   - *Cortes da lista*: junta os tempos da lista, do vídeo aberto
   - *Cortes já gerados*: clique em **+ Escolher cortes…**, marque os arquivos que quer (de qualquer aula, ou use **Outro vídeo do PC…**) e ajuste a ordem com ▲ ▼. O resultado vai para `Cortes/Montagens/` e nunca sobrescreve uma montagem anterior
   - *Vinhetas*: escolha uma **Abertura** e/ou um **Encerramento**. Coloque os arquivos (PNG, JPG ou vídeo) na pasta `Vinhetas/` e eles aparecem na lista, ou use **…** para pegar de outro lugar. Imagem fica na tela pelo tempo que você definir (padrão 3 s) e usa a cor do fundo dela nas laterais. Com **Colocar em cada corte gerado** ligado, a vinheta entra em todos os cortes (e não só na montagem)
5. Clique em **Gerar**: o resultado vai para `Cortes/<nome do vídeo>/`

Também é possível editar qualquer vídeo que já esteja no PC com **Escolher vídeo do PC...** dentro do editor.

## Estrutura do código

```
main.py                    ponto de entrada (e o modo --ytdlp usado pelo .exe)
downloader_pro/
  config.py                pastas e constantes
  tempos.py                conversão de tempos (31:31 ↔ segundos)
  arquivos.py              nomes de arquivo, limpeza de temporários, abrir pasta
  cookies.py               cookies do YouTube
  ytdlp.py                 download de vídeo e MP3, tradução dos erros
  cortes.py                ffmpeg: corte, mistura de áudio, placa de vídeo
  juncao.py                ffmpeg: juntar cortes com transição e música
  tema.py                  cores e componentes visuais
  player.py                player VLC para marcar cortes
  lista_cortes.py          tabela de cortes (início / fim / nome)
  automatico.py            partes iguais e momentos fortes (análise de áudio)
  janela_automatico.py     janela dos cortes automáticos
  divisao.py               divide um vídeo em partes por tamanho (sem recodificar)
  atualizador.py           atualiza o yt-dlp sem recompilar (Atualizações/yt-dlp.zip)
  projeto.py               salva e abre o projeto do editor (Projeto salvo.json)
  formatos.py              formato vertical 9:16 (filtros do ffmpeg)
  pagina_converter.py      página Converter (vídeos do PC para outro formato)
  titulos.py / pagina_titulos.py  gerador de títulos de vídeo
  pagina_postar.py / robo_youtube.py / agenda.py / lixeira.py  postagem automática no YouTube
  lote.py                  cortes em paralelo e retomada do lote (.progresso.json)
  painel_saida.py          card de saída (WhatsApp, volume, placa, paralelos, retomar)
  painel_vinhetas.py       abertura/encerramento (montagem e cada corte)
  painel_audio.py          escolha das músicas de fundo
  trilha.py                junta várias músicas numa trilha (sequência, transição, repetição)
  lista_arquivos.py        lista de arquivos escolhidos com ▲ ▼ ✕
  midia.py                 dados de arquivos de vídeo/áudio (ffprobe)
  painel_montagem.py       opção de juntar os cortes
  seletor.py               janelas para escolher cortes já gerados e músicas
  editor.py                página Editar (janela, player, lista e projeto salvo)
  geracao.py               página Editar: geração dos cortes, montagem e vinhetas em segundo plano
  biblioteca.py            página Biblioteca
  interface.py             janela principal com menu lateral (Baixar · Editar · Biblioteca)
  pagina_baixar.py         página Baixar (download de vídeo e MP3)
  avisos.py                avisos discretos no canto da janela
  sistema.py               utilitários de janela e processos
testes/                    testes automáticos (agenda, títulos, tempos, nomes, lote, formatos)
```

## Testes automáticos

Rodam em menos de 1 segundo, sem abrir janelas nem usar o ffmpeg. Dê duplo clique em `Rodar testes.bat` ou, no terminal:

```
python -m unittest discover -s testes -t .
```

Rode depois de mexer em `agenda.py`, `titulos.py`, `lote.py`, `formatos.py` ou `tempos.py`.

## Problemas comuns

| Erro | Solução |
|---|---|
| `Sign in to confirm you're not a bot` | Exporte os cookies de novo (veja acima) |
| `No video formats found` / `page needs to be reloaded` | `python -m pip install -U "yt-dlp[default]"` |
| `This live event has ended` | A live acabou de terminar e o YouTube ainda está processando; tente mais tarde |
