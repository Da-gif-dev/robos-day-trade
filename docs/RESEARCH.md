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

## Como reproduzir

```powershell
daytrade-bot research --demo --sessions 120 --seed 42 --verify-seed 57 --verify-seed 83 --details --report reports/validacao.json
```

Use um nome novo para cada relatório. As séries sintéticas incluem dias com tendência de alta, tendência de baixa, reversão à média e maior volatilidade. As sementes extras repetem a configuração congelada sem nova seleção.

```powershell
daytrade-bot research --csv data/candles.csv --symbol ATIVO --source "Exportação autorizada" --price-basis "Preços sem ajuste" --session-start 09:00 --session-end 10:00 --utc-offset-minutes=-180 --interval 1 --report reports/historico.json
```

O CSV deve conter `timestamp,open,high,low,close,volume`. O timestamp marca a abertura do candle e inclui offset UTC. A janela é inclusiva no início e exclusiva no fim. Forneça ao menos 60 sessões completas com pelo menos 22 candles por sessão. O offset é fixo para o lote, portanto trate mudanças de horário antes da importação. Confira sessões inteiras ausentes, calendário, ajustes, vencimentos, liquidez e licença na fonte. A validação local detecta lacunas dentro dos dias fornecidos. Ela registra o hash do CSV e a procedência declarada.

## Critérios de avaliação

1. Teste 27 combinações de famílias, janelas e stops. Use três rodadas cronológicas com treino expansivo e validação nos blocos seguintes.
2. Selecione a configuração congelada pela média de retorno líquido menos 0,75 vezes o drawdown nas três janelas de validação. Os resultados do walk-forward também mostram o desempenho da candidata escolhida a cada rodada usando exclusivamente o treino anterior.
3. Use os últimos 20% das sessões, com mínimo de 15, como teste final. Compare com ficar sem posição, dobre os custos e acrescente um candle de atraso às ordens de sinais no teste de estresse.
4. Verifique lucro líquido positivo nos dois cenários, no mínimo 30 trades em cada um, fator de lucro a partir de 1,10, drawdown de até 3%, lucro em duas das três janelas e em pelo menos metade dos parâmetros vizinhos. Exija também limite inferior positivo no intervalo empírico por blocos de sessões sob estresse.
5. Um CSV histórico que passe recebe `review_for_external_paper`. Séries sintéticas recebem `research_only`. O relatório registra `live_ready: false`.

Os critérios são escolhas de engenharia para esta primeira rodada. Guarde o relatório original e use um novo lote cronológico se mudar regras após ver o teste final.

## Resultado da primeira rodada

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
