# Como revisar as 1.419 posições da playlist

O catálogo do projeto conserva a numeração original que o YouTube apresenta quando a opção **Exibir vídeos indisponíveis** está ativa. A conferência encontrou **1.323 links** e **96 posições sem link público**. As posições sem identificação ficam na fila de acesso. O registro anterior numerava somente os itens visíveis. A correspondência entre os dois registros usa o ID estável do vídeo. [Playlist de origem](https://www.youtube.com/playlist?list=PL4dPKG5K74yEOoJl7ZjNyFrh3XYhs66hH) · [Catálogo das 1.419 posições](catalogo_playlist_win.json) · [Notas já publicadas](ESTUDO_PLAYLIST_WIN.md).

O catálogo reúne 246 revisões de trechos. As posições 254, 263 e 264 aguardam recuperação das legendas. A sequência de aulas novas após este lote começa na posição 277. Sete vídeos foram registrados como acessíveis pelo player sem legendas. Revisões por trecho, cobertura integral do conteúdo pela legenda ou pelo áudio e cobertura integral do vídeo têm contagens próprias. [Lote 02](REVISAO_PLAYLIST_WIN_LOTE_02.md) · [Lote 03](REVISAO_PLAYLIST_WIN_LOTE_03.md) · [Lote 04](REVISAO_PLAYLIST_WIN_LOTE_04.md) · [Lote 05](REVISAO_PLAYLIST_WIN_LOTE_05.md) · [Lote 06](REVISAO_PLAYLIST_WIN_LOTE_06.md) · [Lote 07](REVISAO_PLAYLIST_WIN_LOTE_07.md) · [Lote 08](REVISAO_PLAYLIST_WIN_LOTE_08.md).

O catálogo mantém duração em segundos e disponibilidade de legendas quando verificadas. Data de publicação desconhecida fica nula. As notas guardam janelas, regras e pendências. A associação com versão implementada e avaliação está na [matriz de evidências](STRATEGY_EVIDENCE_MATRIX.md).

## Escolher o próximo lote

No PowerShell, na raiz do projeto, defina `PYTHONPATH` e use a fila adequada.

```powershell
$env:PYTHONPATH = 'src'
python -m daytrade_bot.playlist_review status
python -m daytrade_bot.playlist_review lote --fila novas --limite 12
python -m daytrade_bot.playlist_review lote --fila conteudo --limite 12
python -m daytrade_bot.playlist_review lote --fila video --limite 12
python -m daytrade_bot.playlist_review lote --fila acesso --limite 12
python -m daytrade_bot.playlist_review item 10
```

| Fila | Quando usar |
|---|---|
| `novas` | Aulas identificadas ainda sem revisão registrada. |
| `conteudo` | Fontes disponíveis que ainda têm lacunas na revisão do conteúdo. |
| `video` | Fontes disponíveis que ainda têm lacunas na conferência audiovisual. |
| `acesso` | Posições sem link público nem arquivo local. |
| `arquivo` | Arquivos locais prontos para examinar. |

`--a-partir` restringe um lote à posição indicada e seguintes. O campo `via` indica se o próximo acesso é pelas legendas do YouTube, pelo player sem legenda, por um arquivo local ou por uma fonte que ainda precisa ser disponibilizada.

## Revisar e guardar o progresso

1. Se houver legenda pública na página, leia o conteúdo e capture os horários, condições, parâmetros e limitações da aula. Use o vídeo nos trechos em que a imagem é necessária para interpretar o gráfico, o indicador ou a execução. Quando a aula estiver disponível sem legenda, revise o vídeo pelo player e registre os trechos vistos. [Como o YouTube disponibiliza legendas automáticas](https://support.google.com/youtube/answer/6373554?hl=pt-BR).
2. Para usar legendas ou mídia que você tem autorização para compartilhar, coloque o arquivo em `data/playlist-win/`, com o ID do vídeo e a extensão. Por exemplo, `Tux6OrLXyUg.srt` ou `Tux6OrLXyUg.mp4`. Para uma posição sem ID público, use `pos-0010.mp4` ou `pos-0010.srt` após confirmar que a fonte corresponde ao item original. A fila `arquivo` encontra os formatos SRT, VTT, TXT, MP4, WebM, MKV, WAV, MP3 e M4A. A revisão de uma fonte indisponível depende de o responsável disponibilizar o vídeo, uma legenda ou uma cópia autorizada. A API de download de legendas do canal exige permissão de edição. [Referência oficial da API](https://developers.google.com/youtube/data/reference/rest/v3/captions/download).
3. Registre cada intervalo examinado com método `legenda`, `audio` ou `video`, duração, fonte e uma nota própria. O intervalo de cada exemplo deve corresponder ao material realmente consultado. `--inicio`, `--fim` e `--duracao` aceitam segundos ou horários como `00:03:20`.

```powershell
# Exemplo de como registrar um trecho após examinar a aula
python -m daytrade_bot.playlist_review registrar 1 --metodo legenda --inicio 1:11 --fim 3:09 --duracao 5:50 --fonte 'Transcrição pública do YouTube' --nota 'A aula configura o vencimento do WIN e escolhe o período do gráfico.'
python -m daytrade_bot.playlist_review item 1
```

O registro local fica em `reports/playlist_win.sqlite3`. A fila é recalculada a cada execução e os intervalos podem ser registrados em turnos separados. O status só avança para cobertura integral quando os registros de um método cobrem a duração inteira, sem lacunas. O método `video` é o único que conclui a cobertura audiovisual. Os arquivos de mídia e o banco de revisão local permanecem nas pastas ignoradas pelo Git.

## Triagem em lote

O comando `triagem` examina legendas autorizadas salvas localmente, vincula arquivos ao catálogo, contabiliza as marcas de fala e cria links com timestamps. Aceita TXT com linhas no formato `[MM:SS] fala` ou `[HH:MM:SS] fala`, SRT e VTT. Use o ID da aula no nome do arquivo. As exportações TXT do navegador seguem o padrão `youtube-ID-identificador.txt` e têm o ID interno conferido. Um TXT avulso sem ID interno depende da associação feita pelo operador ao nomeá-lo.

```powershell
$env:PYTHONPATH = 'src'
python -m daytrade_bot.playlist_review triagem --legendas data/playlist-win --a-partir 166 --ate 195
python -m daytrade_bot.playlist_review triagem --legendas data/playlist-win --a-partir 166 --ate 195 --tema renko
python -m daytrade_bot.playlist_review triagem --legendas data/playlist-win --a-partir 166 --ate 166 --top 0 --excertos
```

1. Reúna legendas em lotes curtos usando o recurso público de transcrição do YouTube ou arquivos fornecidos com autorização. Guarde os arquivos em `data/playlist-win` ou `reports/` antes de iniciar outro lote. [Transcrições públicas](https://support.google.com/youtube/answer/15930243?hl=pt-BR) · [API de download para quem tem permissão de edição](https://developers.google.com/youtube/data/reference/rest/v3/captions/download).
2. Leia primeiro as janelas sugeridas. A ordem favorece passagens com vários termos técnicos, especialmente quando aparecem junto a termos de entrada e saída. A opção `--tema` reduz o conjunto a um assunto. Use `--top 0` para seguir todas as janelas cronologicamente, inclusive as de baixa pontuação. A opção `--excertos` permite conferir a fala no ambiente local.
3. Se a legenda disser apenas “aqui”, confira o gráfico no player. Se faltar legenda, revise pelo áudio ou pelo vídeo. Uma transcrição automática de arquivo audiovisual local depende de o operador ter autorização sobre o arquivo. Use os horários reais e deixe pendentes os detalhes que o material disponível não resolve.
4. Registre a nota original, o link com timestamp e a regra ensinada. Documente separadamente o que o projeto escolheu adaptar e o estado do teste. O comando de triagem só lê as legendas. O registro de revisão e a cobertura integral continuam dependentes dos intervalos efetivamente examinados e da duração confirmada.

No lote piloto foram indexadas 26 transcrições, 16.093 marcações e 800 janelas com fala. Na primeira passagem, uma janela por aula foi selecionada para leitura e gerou as notas publicadas. A revisão integral continua na fila de conteúdo. [Lote 06](REVISAO_PLAYLIST_WIN_LOTE_06.md).
