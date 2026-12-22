# Pesquisa e simulação dos agentes

O comando `research` testa três hipóteses compradas, com uma posição por vez e liquidação intradiária. O exemplo usa unidades de um ativo fictício, capital de 25.000 unidades monetárias e horários demonstrativos. Para contratos futuros seria preciso modelar multiplicador, valor do tick, margem, vencimento e rolagem.

| Agente | Decisão |
|---|---|
| Dados | Recebe OHLCV, valida preços finitos, timestamps únicos em ordem, offset e continuidade de candles em cada sessão presente. |
| Sinais | Testa média móvel para tendência, quebra de máxima recente para rompimento e desvio da média para reversão. Cada hipótese só usa candles encerrados. |
| Risco | Calcula quantidade inteira usando orçamento por trade, saldo, distância do stop, custos previstos, teto financeiro e perda disponível no dia. Reserva uma ordem de saída, veta saltos excessivos na abertura e trava entradas após atingir a perda diária. |
| Execução | Envia a intenção à corretora local na próxima abertura elegível. Deduplica ordens em memória, aplica spread, slippage, corretagem e encerra a posição até o fim da sessão. |
| Auditoria | Apura lucro líquido por sessão e operação, taxa de acerto, payoff, fator de lucro, drawdown, exposição, custos e motivos de rejeição. |
| Avaliação | Compara configurações, congela a candidata, mede robustez em períodos seguintes e emite o resultado dos critérios. |
| Monte Carlo | Reamostra blocos da validação em processos locais e compara a faixa desfavorável de cada candidata com caixa. |

## Como reproduzir

```powershell
daytrade-bot research --demo --sessions 120 --seed 42 --simulations 4096 --workers 4 --verify-seed 57 --verify-seed 83 --details --report reports/validacao.json
```

Use um nome novo para cada relatório. As séries sintéticas incluem dias com tendência de alta, tendência de baixa, reversão à média e maior volatilidade. As sementes extras repetem a configuração congelada sem nova seleção.

```powershell
daytrade-bot research --csv data/candles.csv --symbol ATIVO --source "Exportação autorizada" --price-basis "Preços sem ajuste" --session-start 09:00 --session-end 10:00 --utc-offset-minutes=-180 --interval 1 --report reports/historico.json
```

O CSV deve conter `timestamp,open,high,low,close,volume`. O timestamp marca a abertura do candle e inclui offset UTC. A janela é inclusiva no início e exclusiva no fim. Forneça ao menos 60 sessões completas com pelo menos 22 candles por sessão. O offset é fixo para o lote, portanto trate mudanças de horário antes da importação. Confira sessões inteiras ausentes, calendário, ajustes, vencimentos, liquidez e licença na fonte. A validação local detecta lacunas dentro dos dias fornecidos. Ela registra o hash do CSV e a procedência declarada.

## Critérios de avaliação

1. Teste 27 combinações de famílias, janelas e stops. Use três rodadas cronológicas com treino expansivo e validação nos blocos seguintes.
2. Reproduza cada janela de validação com custos base e estresse. No estresse, dobre os custos e acrescente um candle de atraso às ordens de sinais. O walk-forward também mostra a candidata escolhida em cada rodada usando somente o treino anterior.
3. Reamostre P&L diário em blocos de 3, 5 ou 10 sessões dentro de cada janela, reduzindo o tamanho do bloco quando necessário. Use as mesmas datas sorteadas para todas as candidatas e ambos os perfis. Em cada cenário, pegue a menor pontuação de retorno líquido menos 0,75 vezes o drawdown de fechamento. Ordene pelo percentil 5 dessa distribuição. Caixa vence quando a melhor pontuação ativa for zero ou negativa.
4. Congele a melhor candidata ativa e use os últimos 20% das sessões, com mínimo de 15, como teste final. Se caixa vencer, esse teste da candidata é marcado como diagnóstico. Para avançar, exija seleção ativa, lucro líquido positivo nos dois perfis, no mínimo 30 trades em cada um, fator de lucro a partir de 1,10, drawdown de até 3%, lucro em duas das três janelas e em pelo menos metade dos parâmetros vizinhos. Exija também limite inferior positivo no intervalo empírico por blocos de sessões sob estresse.
5. Um CSV histórico que passe recebe `review_for_external_paper`. Séries sintéticas recebem `research_only`. O relatório registra `live_ready: false`.

Os 4.096 cenários padrão rodam em lotes de 256. A semente `--mc-seed` e o índice do cenário tornam a classificação reproduzível com um ou vários processos. Os cenários reamostram P&L diário já calculado pelo replay e preservam trechos consecutivos. A frequência de perda é a fração das reamostragens e o drawdown simulado usa fechamentos diários. Os cenários compartilham a mesma amostra de validação. Guarde o relatório original e use um novo lote cronológico se mudar regras após ver o teste final. [Pesquisa sobre sobreajuste em backtests](https://escholarship.org/content/qt4hn4t174/qt4hn4t174.pdf) e [pesquisa sobre bootstrap para séries dependentes](https://users.ssc.wisc.edu/~behansen/718/Politis%20Romano.pdf).

### Elegibilidade e métricas adicionais

Nos replays em candles do WIN, a aprovação exige `--fresh-after` e início da amostra final posterior ao último pregão consultado, incluindo 28/11/2025. A declaração e o bloqueio de datas conhecidas protegem a seleção. A origem dos dados e a efetiva novidade do lote precisam ser auditoradas junto com a declaração. Um lote reutilizado ou sem declaração permanece em pesquisa.

O bloco `performance` calcula expectância líquida por operação encerrada, sequência máxima de operações com perda e retornos diários sobre o saldo anterior. Sharpe usa desvio-padrão amostral, Sortino usa desvio quadrático abaixo de zero, ambos com referência diária zero e escala de 252 sessões. Calmar divide o rendimento geométrico anualizado pelo drawdown registrado e requer pelo menos 60 sessões. Divisões sem denominador válido retornam nulo. Essas métricas descrevem a amostra. Purga, embargo, DSR e PBO exigem um desenho de pesquisa com matriz de datas, rótulos e tentativas registrado antes de estimar resultados. [Resultados](BACKTEST_RESULTS.md) · [PBO](https://ssrn.com/abstract=2326253).

## Resultado com Monte Carlo

A rodada com semente 42 para os dados e 991 para o Monte Carlo comparou as 27 candidatas em 4.096 cenários com quatro processos. A candidata escolhida na validação foi rompimento de 16 candles com stop de 0,30%. Seu percentil 5 na pontuação ajustada a risco foi +1,09 para a validação reamostrada, acima da posição em caixa.

| Teste reservado sintético | Operações | Retorno líquido | Drawdown máximo | Fator de lucro |
|---|---:|---:|---:|---:|
| Base | 35 | +2,40% | 0,51% | 2,18 |
| Estresse | 35 | +0,27% | 0,86% | 1,09 |

O teste reservado abrangeu 24 sessões. Sob estresse, o fator de lucro ficou abaixo de 1,10 e o intervalo empírico de 95% para o P&L médio por sessão foi de −13,56 a +20,05 unidades monetárias. A configuração ficou em pesquisa. As réplicas sintéticas 57 e 83 usaram a configuração congelada e tiveram retorno sob estresse de +11,69% e +12,05% em 120 sessões cada. Elas compartilham o mesmo gerador de regimes.

## Resultado anterior ao agente Monte Carlo

A semente 42 gerou 120 sessões. A configuração selecionada foi rompimento com janela de 11 candles e stop de 0,30%. O período reservado foi de 15 de maio a 17 de junho de 2024 no calendário sintético.

| Cenário sintético | Sessões | Operações | Retorno líquido | Drawdown máximo |
|---|---:|---:|---:|---:|
| Período reservado, custos base | 24 | 40 | +2,63% | 0,46% |
| Período reservado, estresse | 24 | 42 | +0,64% | 0,95% |
| Réplica 57, estresse | 120 | 178 | +7,78% | 1,23% |
| Réplica 83, estresse | 120 | 167 | +10,68% | 1,96% |

Seis dos sete critérios passaram. No período reservado sob estresse, o intervalo empírico de 95% do P&L médio por sessão foi de −13,04 a +26,58 unidades monetárias. Como o limite inferior ficou abaixo de zero, a candidata ficou em `research_only`. As réplicas usam o mesmo gerador de regimes, com novos números aleatórios.

## Hipóteses de execução

O stop de uma posição comprada usa a abertura quando o preço salta abaixo do stop e usa o nível do stop se a mínima do candle o tocar. O replay trata ordens como executadas integralmente, com liquidação no último fechamento em horário agendado. A perda diária é verificada a cada abertura e fechamento e pode ultrapassar o limite em gaps. A exposição é aproximada por candle e o drawdown usa as marcações disponíveis de abertura e fechamento. Livro de ofertas, fila, impacto, preenchimento parcial e perda de conexão real exigem dados e testes externos. [Limitações de paper trading documentadas pela Alpaca](https://docs.alpaca.markets/us/docs/paper-trading).

Para avaliar o avanço, selecione mercado, ativo, fonte histórica, corretora e conta demo. Valide custos específicos, calendários, sessões reais, reconciliação, rejeições, interrupções e preenchimentos parciais antes de avaliar qualquer uso com capital. [Material da CVM sobre os riscos do day trade](https://www.gov.br/cvm/pt-br/assuntos/noticias/2023/cvm-lanca-serie-de-videos-educacionais-sobre-day-trade).
