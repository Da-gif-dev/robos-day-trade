# Pesquisa de WIN inspirada na Wall Street Invest

O estudo usa dez agentes determinísticos de compra e venda no mini-índice da B3. As fontes são aulas e materiais públicos do canal do Prof. Marcos Masuda. A equipe da escola informa milhares de publicações. Este levantamento cobre as famílias abaixo. As confirmações, os níveis e os parâmetros marcados como escolhas da pesquisa tornam os exemplos reproduzíveis. [Canal Wall Street Invest](https://www.youtube.com/@wallstreetinvest) e [programa publicado](https://ead.wallstreetinvest.com.br/curso/programa-formacao-day-trade).

O [estudo da playlist](ESTUDO_PLAYLIST_WIN.md) registra a cobertura do catálogo, as novas transcrições e as variantes a comparar para cada agente.

A [comparação de M1, M2 e M5](TEMPOS_GRAFICOS_WIN.md) registra os 30 testes pareados e duas regras específicas das aulas da Atom e do Masuda.

## Regras e fontes

MME significa média móvel exponencial. Os gráficos M5 e M15 são formados de cinco e quinze candles M1 completos. A regra de venda espelha a de compra. Quando a tabela menciona rompimento, o gatilho fica um tick além do extremo do candle de sinal, com validade de dois candles do gráfico a partir da primeira oportunidade de execução.

| Agente | Fonte pública | Regra da versão simulada e escolhas da pesquisa |
|---|---|---|
| MME e Keltner, M1 | [Aula de cruzamento, a partir de 6:33](https://www.youtube.com/watch?v=ISnxpfuGlLU&t=393s) e [parâmetros publicados](https://www.wallstreetinvest.com.br/estrategia-day-trade-cruzamento-de-medias-com-canais-de-keltner) | Cruzamento MME 5/21 do lado favorável da MME 72 e a favor de sua inclinação. Canal MME 20 ± 2,5 ATR20. Alvo na banda favorável e stop um tick além da banda oposta, fixados no sinal. A inclinação em cinco candles é a regra objetiva da pesquisa para filtrar lateralização. |
| MME, MACD, HiLo e VWAP, M1 | [Aula prática, configuração em 1:48–3:48 e gatilho em 5:45–8:30](https://www.youtube.com/watch?v=Ixws2BLQbO8&t=108s) | Cruzamento MME 5/21 e rompimento do candle de força, confirmados por HiLo 5 e MACD 55/26/9 com MME 9 sobre o histograma. A pesquisa fixa o limiar do histograma em ±10, o alvo no próximo nível de VWAP ou banda até a segunda banda favorável e o stop um tick além do candle. A demonstração tem dois contratos com saídas parciais. O simulador usa um contrato. |
| HiLo e bandas VWAP, M1 | [Aula prática de HiLo e VWAP Bands, a partir de 1:32 e 3:30](https://www.youtube.com/watch?v=LrpPycvYmo0&t=92s) | Virada do HiLo 9. Um candle posterior da cor do sinal confirma a virada, como regra objetiva para o alerta de coloração da aula. Stop no candle e alvo no próximo nível de VWAP ou banda até a segunda banda favorável. Os alvos são fixos na pesquisa. |
| MME deslocada, M5 | [Aula de médias deslocadas, a partir de 7:23](https://www.youtube.com/watch?v=o9oklF3JkD4&t=443s) e [transcrição pública](https://tubesum.app/v/setup-day-trade-cruzamento-de-medias-moveis-deslocadas) | MME 9 comparada com a mesma MME de um candle anterior. Confirmação por dois candles na direção do cruzamento e MACD. O replay espera reteste da média com fechamento favorável de dois a seis candles após o cruzamento, executa na abertura elegível e usa 1:1 com stop no candle. A aula demonstra a técnica em outro mercado. |
| Rompimento de candle, M15 | [Leitura de candles na prática](https://www.youtube.com/watch?v=lrlGFAqPyWY) e [descrição da aula de 20 sinais](https://guapify.com/20-sinais-de-entrada-para-ganhar-no-dinheiro-no-day-trade-leitura-de-candlestick-price-action/) | Define candle de força com corpo de pelo menos 60% do intervalo e filtro MME 21. Compra acima da máxima, stop abaixo da mínima e projeção de 100% do candle a partir do gatilho. Corpo mínimo e filtro são escolhas da pesquisa. |
| Martelo e Fibonacci, M5 | [Curso introdutório com Martelo e Fibonacci](https://www.wallstreetinvest.com.br/curso-meu-primeiro-day-trade) | Martelo na compra ou estrela cadente na venda. Pavio de pelo menos duas vezes o corpo, pavio oposto até um corpo e inclinação anterior da MME 9 contra a entrada. Rompe o candle com projeção de 161,8% da sua amplitude e stop no outro extremo com um tick de folga. |
| Engolfo, M5 | [Série prática de candlestick](https://www.youtube.com/watch?v=lrlGFAqPyWY) | Corpo cobre o anterior de cor oposta, com inclinação anterior da MME 9 contra a nova direção. Entrada no rompimento, stop além dos dois candles e alvo a 1,5 vez o risco em pontos. |
| Retorno à média, M1 | [Aula de retorno à média no WIN](https://www.youtube.com/watch?v=OW11O2CtaeE) e [transcrição pública](https://tubesum.app/v/day-trade-scalper-mean-return-strategy-mini-index-1-minute-candle-new) | Fechamento anterior fora da borda mais distante entre Keltner 20/2,5 e Bollinger 20/2, com IFR14 até 30 na compra ou a partir de 70 na venda. Entrada após recuperar a borda, mira na MME 7 e stop além dos dois candles. |
| 9.1, Estocástico e Fibonacci, M5 | [Aula prática no WING23](https://www.youtube.com/watch?v=k_08UYNUwEw) e [referência do 9.1](https://ajuda.nelogica.com.br/hc/pt-br/articles/9739530172059-Setup-9-1-de-compra-e-venda) | Virada da inclinação da MME 9, candle de força e confirmação %K/%D do estocástico lento 14/3/3. Rompimento do candle que virou a média, com stop no outro extremo e projeção de 161,8%. Validade fixa do gatilho, ausência de stop móvel e proporções são escolhas da pesquisa. |
| IFR e rompimento de média, M5 | [Aulas 13 e 14 do módulo de indicadores](https://ead.wallstreetinvest.com.br/curso/programa-formacao-day-trade) | O programa confirma a combinação de indicadores. A regra experimental usa cruzamento do fechamento com a MME 21 e IFR14 ascendente a partir de 55, ou descendente até 45. Entrada no rompimento, stop no outro extremo e alvo de 1,5 vez a distância do stop. |

O código usa MME inicializada no primeiro fechamento da janela, ATR e IFR com suavização de Wilder, bandas de Bollinger pelo desvio populacional dos 20 fechamentos anteriores e VWAP aproximada pelo preço típico do candle ponderado pelo volume. A janela de aquecimento e o reset diário podem produzir valores diferentes dos indicadores em um gráfico contínuo do Profit. O programa do canal também inclui ADX, CCI, TRIX e outros padrões. A [pesquisa de Renko](RENKO_WIN.md) cobre o pullback na MME 21 com negócios em sequência. [Programa completo](https://ead.wallstreetinvest.com.br/curso/programa-formacao-day-trade).

## Histórico e execução

Foram usadas 1.223 sessões M1 do pacote BTG-ATS-A26 de 07/01/2020 a 28/11/2025. O desenvolvimento usou 574 sessões até 2022, a validação usou 230 em 2023 e a avaliação final usou 419 em 2024 e 2025. Foram excluídos 36 dias de mudança de vencimento ou sem observação anterior comparável e 207 com janela incompleta ou minutos a mais. O histórico publicado pode escolher o vencimento usando volume do próprio dia. Excluir as trocas observadas reduz esse efeito. Os anos 2024 e 2025 já serviram a outras pesquisas do projeto. Esta revisão reaplicou esse histórico após conferir as três aulas originais e corrigir seus intervalos e indicadores. Os resultados abaixo são diagnósticos históricos. [Base BTG-ATS-A26](https://alphalab.btgpactual.com/datasets/publication:7a74b3ae-90e0-4393-b1e0-01e61c0bedba).

O replay usa candles M1 de 09h às 17h em Brasília e zera no último fechamento. O sinal só fica disponível depois do fechamento integral do candle de referência. Cada agente começa com R$ 25 mil e usa um contrato por vez, com máximo de quatro operações por sessão, orçamento de R$ 160 por entrada, bloqueio após R$ 250 em perda realizada no dia e patrimônio mínimo de R$ 5 mil acrescido do risco estimado. Um gap no stop pode exceder o orçamento. Cinco pontos de WIN valem R$ 1 por contrato. [Especificação do mini-Ibovespa](https://b3.com.br/pt_br/produtos-e-servicos/negociacao/renda-variavel/futuro-mini-de-ibovespa.htm).

O cenário base cobra R$ 0,50 e um tick por lado. O estresse cobra R$ 1 e dois ticks por lado e posterga a primeira execução elegível em um minuto. Atraso, gaps e filtros de risco podem mudar quais ordens executam. Os custos são hipóteses. Se alvo e stop ficarem ambíguos no mesmo candle após a abertura, o simulador assume stop. O horário intrabar do relatório identifica o minuto do evento. A simulação usa preenchimento integral, sem fila ou livro de ofertas.

### Diagnóstico final em 419 sessões

| Agente | Operações base | Líquido base | Operações estresse | Líquido estresse | Fator de lucro estresse |
|---|---:|---:|---:|---:|---:|
| MME e Keltner | 90 | −R$ 1.020 | 329 | −R$ 2.365 | 0,66 |
| MME, MACD, HiLo e VWAP | 180 | −R$ 765 | 117 | −R$ 959 | 0,59 |
| HiLo e bandas VWAP | 1.669 | −R$ 6.069 | 1.619 | −R$ 11.448 | 0,43 |
| MME deslocada | 494 | −R$ 1.356 | 136 | −R$ 424 | 0,83 |
| Rompimento de candle | 454 | −R$ 4.433 | 192 | −R$ 3.718 | 0,42 |
| Martelo e Fibonacci | 1.131 | −R$ 5.534 | 859 | −R$ 6.964 | 0,64 |
| Engolfo | 1.337 | −R$ 2.846 | 1.268 | −R$ 6.889 | 0,80 |
| Retorno à média | 163 | −R$ 618 | 166 | −R$ 1.111 | 0,32 |
| 9.1, Estocástico e Fibonacci | 1.203 | −R$ 8.473 | 1.048 | −R$ 10.469 | 0,64 |
| IFR e rompimento de média | 446 | −R$ 2.973 | 417 | −R$ 3.276 | 0,72 |

O Monte Carlo comparou 4.096 reamostragens da validação de 2023 e escolheu caixa antes de rodar 2024–2025. A configuração de cada agente foi fixa. Sensibilidade de parâmetros, verificação tick a tick e confirmação prospectiva em 2026 ficaram pendentes.

## Revisão com contexto de mercado

A versão contextual considera os 30 minutos encerrados no momento em que o sinal fica disponível. Divide o deslocamento absoluto pela soma das variações entre fechamentos, incluindo a variação da primeira abertura até seu fechamento. Mede assim quanto do movimento ocorreu em uma direção. Os limiares são escolhas de pesquisa para tornar verificável a orientação das aulas sobre tendência e lateralização. [Playlist do estudo](https://www.youtube.com/playlist?list=PL4dPKG5K74yEOoJl7ZjNyFrh3XYhs66hH).

| Contexto | Agentes | Regra |
|---|---|---|
| Seguir a direção | MME e Keltner, MME com MACD, MME deslocada, rompimento de candle e IFR | Deslocamento na direção da entrada e eficiência de pelo menos 0,25. |
| Reverter um movimento | HiLo e VWAP, martelo, engolfo e 9.1 | Deslocamento contra a entrada e eficiência de pelo menos 0,25. |
| Operar retorno à média em lateralização | Retorno à média | Eficiência de até 0,30. |

O rompimento fica cancelado quando o mercado invalida seu stop em um minuto anterior ao preenchimento, inclusive durante a espera sob estresse. Quando um minuto elegível toca tanto a entrada quanto o stop, vale o tratamento adverso do replay.

### Diagnóstico da versão contextual em 419 sessões de 2024–2025

| Agente | Operações base | Líquido base | Operações estresse | Líquido estresse |
|---|---:|---:|---:|---:|
| MME e Keltner | 1 | −R$ 38 | 11 | −R$ 100 |
| MME, MACD, HiLo e VWAP | 1 | +R$ 71 | 1 | +R$ 68 |
| HiLo e bandas VWAP | 352 | −R$ 1.502 | 245 | −R$ 1.701 |
| MME deslocada | 108 | +R$ 45 | 46 | +R$ 132 |
| Rompimento de candle | 271 | −R$ 2.882 | 139 | −R$ 2.553 |
| Martelo e Fibonacci | 271 | −R$ 1.538 | 207 | −R$ 2.011 |
| Engolfo | 210 | −R$ 248 | 199 | −R$ 1.247 |
| Retorno à média | 59 | −R$ 194 | 71 | −R$ 557 |
| 9.1, Estocástico e Fibonacci | 6 | R$ 0 | 4 | −R$ 45 |
| IFR e rompimento de média | 81 | −R$ 1.054 | 72 | −R$ 1.008 |

O Monte Carlo manteve caixa na validação de 2023. A MME deslocada perdeu R$ 190 sob estresse naquele ano e R$ 48 em 2024. Em 2024–2025, o intervalo empírico de 95% da média diária incluiu zero e retirar as três melhores sessões levou o resultado sob estresse a −R$ 32. Em uma replicação em 737 sessões de 2016–2019 da mesma fonte, as regras congeladas perderam R$ 243 em 213 operações base e R$ 392 em 105 operações sob estresse. A combinação MACD teve apenas uma operação por perfil no diagnóstico. A decisão ficou em pesquisa para todos os agentes.

## Repetir no simulador local

O simulador é gratuito e usa a biblioteca padrão do Python. Exporte M1 com `timestamp,open,high,low,close,volume`, preços sem ajuste, volume negociado e timestamp de abertura com offset explícito. Prepare uma série com um contrato por sessão e política de rolagem documentada, sem usar informação posterior ao momento da decisão. Separe os arquivos por datas, sem repetir sessões. Cada CSV pode ter até 250.000 candles e 32 MiB. A pesquisa precisa de 60 sessões completas ou mais em cada período.

```powershell
$env:PYTHONPATH = 'src'
python -m daytrade_bot.win_research --csv data/win-2022.csv --csv data/win-2023.csv --csv data/win-2024.csv --validation-start 2023-01-01 --holdout-start 2024-01-01 --source 'Histórico autorizado de WIN' --price-basis 'Contratos sem ajuste, rolagem por regra registrada' --report reports/wsi-meu-teste.json --details
```

O comando usa a versão contextual por padrão e aceita `--rules original` para repetir a versão anterior. Registra a escolha em `wsi-meu-teste.selection.json` antes de simular o período final. O relatório com `--details` inclui entradas, saídas e P&L por operação para conferir no Replay. Informe um período final que tenha ficado fora dos experimentos anteriores ao reproduzir a validação.

Use `--rules playlist` para a variante de cada agente descrita no [estudo](ESTUDO_PLAYLIST_WIN.md). O filtro com ADX substitui o contexto de eficiência para MME e Keltner. Os outros nove preservam o filtro contextual. A versão contextual continua como referência no mesmo simulador.

### Diagnóstico das variantes da playlist

As variantes rodaram nas mesmas 1.223 sessões do BTG, com 419 no bloco final de 2024–2025 já utilizado nas rodadas anteriores. O Monte Carlo manteve caixa na validação de 2023. O teste local foi diagnóstico e o pacote usado não traz os negócios individuais necessários para o Renko 6R.

| Agente | Operações base | Líquido base | Operações estresse | Líquido estresse |
|---|---:|---:|---:|---:|
| MME e Keltner com ADX | 16 | −R$ 316 | 31 | −R$ 383 |
| MME, MACD, HiLo e VWAP com volume | 5 | +R$ 42 | 4 | +R$ 48 |
| HiLo e reteste de VWAP | 19 | −R$ 74 | 15 | −R$ 159 |
| MME deslocada com ordem limitada | 5 | +R$ 17 | 1 | +R$ 24 |
| Rompimento de candle com filtro ATR | 91 | −R$ 1.492 | 77 | −R$ 1.681 |
| Martelo com confirmação e Fibonacci | 8 | +R$ 213 | 7 | +R$ 269 |
| Engolfo próximo de extremo da sessão | 55 | +R$ 134 | 53 | −R$ 200 |
| Retorno à média com CCI | 0 | R$ 0 | 3 | −R$ 20 |
| 9.1 com recuperação do estocástico | 3 | +R$ 31 | 2 | −R$ 4 |
| IFR9 e rompimento de média | 265 | −R$ 2.469 | 247 | −R$ 2.867 |

O martelo com confirmação teve o maior saldo positivo em estresse, com sete operações. O protocolo exige 30 por perfil e uma amostra inédita para avaliação.

## Conferir no Profit em simulação

1. No Replay, solicite o contrato com vencimento correspondente à data do histórico. Selecione a conta **Simulador** e o gráfico M1, M5 ou M15 indicado. Inicie no começo da sessão para carregar o aquecimento e alinhar os candles ao horário de Brasília. [Replay e contas na Nelogica](https://ajuda.nelogica.com.br/hc/pt-br/articles/8865257831195-Como-utilizar-a-Automa%C3%A7%C3%A3o-de-Estrat%C3%A9gias).
2. Para comparar manualmente, configure os indicadores, espere o fechamento do candle de sinal e use a trilha do relatório para conferir direção, horário, preço e motivo de saída. Compare também os casos em que o preço tocou stop e alvo no mesmo minuto.
3. Para rodar automaticamente no Profit, traduza as regras aprovadas em um teste independente para NTSL e confira os sinais no Editor de Estratégias e as ordens na conta Simulador antes de comparar desempenho. O código desta pesquisa executa no simulador Python. [Editor de Estratégias da Nelogica](https://ajuda.nelogica.com.br/hc/pt-br/articles/9165042993691-Editor-de-Estrat%C3%A9gias-Crie-estrat%C3%A9gias-pr%C3%B3prias-atrav%C3%A9s-do-Profit).
