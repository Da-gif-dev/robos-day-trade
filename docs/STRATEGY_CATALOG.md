# Catálogo de estratégias e experimentos

As versões em código estão nos módulos `masuda`, `masuda_refined`, `win_tutorials`, `win_structure` e `renko`. O identificador da estratégia, perfil de custo, versão Git e recorte de dados devem acompanhar cada rodada. [Dez estratégias da playlist](WALL_STREET_INVEST.md) · [M2/M5](TEMPOS_GRAFICOS_WIN.md) · [Renko](RENKO_WIN.md).

| Hipótese | Regras disponíveis ou pré-especificação | Estado |
|---|---|---|
| Cruzamento e continuidade | MME com Keltner, filtros de ADX, MACD e variantes de pullback. Sinais só depois do fechamento. | Diagnósticos disponíveis. |
| Reversão e retomada | Martelo, engolfo, harami, estrela, 1-2-3, inside bar. Cada versão usa extremos observáveis para gatilho e stop. | Diagnóstico em M2/M5. |
| Retorno à média | Combina desvio em bandas com oscilador e saídas definidas. O experimento Keltner M2/M5 exige alinhamento 20/60 e retorno à MME 20. | Diagnóstico negativo para Keltner M2/M5. |
| Renko 6R | Pullback MME 21/72, filtro MACD e variantes isoladas de alvo, validade, entrada pela MME 72, histograma e alinhamentos de três e quatro médias. | Simulação sintética. |
| Opening Range Breakout | Faixa inicial de 30 minutos completos e primeiro fechamento fora dela em M2 ou M5. Gatilho além do candle confirmador e invalidação um tick dentro da faixa. Benchmark caixa. | Diagnóstico negativo. Teste inédito pendente. |
| Estrutura de mercado | BOS com reteste, varredura de pivô, CHoCH pós-varredura e FVG com reteste em M2/M5. | Seleção ficou em caixa. [Regras e diagnóstico](WIN_ESTRUTURA_MERCADO.md). |
| Falso rompimento de faixa e gap de abertura | A hipótese de faixa exige extremos definidos antes da sessão, retorno para dentro e confirmação posterior. O gap de abertura exige contratos e fechamentos comparáveis entre sessões. | Pendente de especificação final e dados. |
| VWAP Pullback e Mean Reversion | Separar reteste direcional de afastamento em lateral. Avaliar P&L por unidade e distinguir VWAP do candle de VWAP por negócio. | Variantes de VWAP disponíveis. Experimentos independentes pendentes. |
| Volatility Expansion e momentum | Comparar amplitude com medida disponível na barra anterior. Testar individualmente. | Filtro ATR existente. Estudo de sensibilidade pendente. |
| Order Flow, absorção, liquidez e Volume Profile | Eventos com negócio, volumes por preço, lado agressor identificado e livro causal onde necessário. Comparar a medida com uma referência simples. | Bloqueado por dados. |
| Intermercado, reversão estatística e confluência | Testar relação variável no tempo, ablação de filtros, estabilidade e custo incremental. | Diagnóstico exploratório local WIN/WDO. Avaliação independente pendente. |
| Seleção probabilística | Comparar modelo calibrado com caixa e um critério determinístico, sem misturar horários de disponibilidade. | Pendente. |

Em cada estratégia, o catálogo de evidências indica onde estão exemplos, regra ensinada, escolhas de formalização e resultados. Saídas por trailing ou parciais exigem especificação e teste próprios. [Matriz de evidência](STRATEGY_EVIDENCE_MATRIX.md).
