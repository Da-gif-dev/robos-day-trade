# Papéis da mesa de pesquisa

Os papéis podem compartilhar componentes. O motor de dados, sinal, risco, avaliação e execução usa código determinístico. Um modelo de linguagem pode apoiar leitura de fontes e auditoria documental. A origem de cada afirmação e as decisões ficam registradas.

| Papel | Implementação atual ou responsabilidade pendente |
|---|---|
| 01 · Chief Trading Officer | Avaliador cronológico consolida candidatas. Se nenhuma superar os critérios, seleciona caixa. Falta resolver conflitos entre sinais simultâneos. |
| 02 · Research Intelligence | Catálogo JSON, fila SQLite, resumos por trecho e referências. Revisão integral pendente. |
| 03 · Market Data Engineer | Leitores de candles e negócios, proveniência e checagem de sequência. Calendário e mapa explícito de rolagem aguardam ingestão. |
| 04 · Tape Reading Specialist | Pendente de negócios com lado agressor conhecido e sequência completa. |
| 05 · Order Book Specialist | Pendente de eventos do livro, incluindo cancelamentos e mudanças no topo. |
| 06 · Price Action Specialist | Padrões de candle, pivôs, rompimentos e reversões nas estratégias WIN. O conjunto de estrutura testa quatro regras em M2 e M5. [Agentes de estrutura](WIN_ESTRUTURA_MERCADO.md). |
| 07 · VWAP Specialist | VWAP aproximada dos candles e bandas. VWAP exata e ancoragem adicional aguardam volume por negócio e protocolo. |
| 08 · Volume Profile Specialist | Pendente de volume por preço, resolução da grade e regra para VAH, VAL e POC. |
| 09 · Opening Range Specialist | Próxima candidata M2/M5. Depende de janela de abertura congelada e calendário. |
| 10 · Trend Following Specialist | Médias, eficiência direcional, pullbacks e Renko. |
| 11 · Mean Reversion Specialist | Retorno à média com bandas e filtros de oscilação. |
| 12 · Market Regime Specialist | Eficiência direcional e ADX causais. Estados probabilísticos e calibração pendentes. |
| 13 · Macro Intelligence | Pendente de calendário com horário efetivo e versões históricas dos dados. |
| 14 · Intermarket Intelligence | Há diagnóstico local exploratório WIN/WDO. Sincronização por disponibilidade e validação para outros ativos pendentes. |
| 15 · Quantitative Researcher | Protocolo, comparações de famílias, Monte Carlo por blocos e intervalos empíricos. |
| 16 · Backtesting Engineer | Replay candles e Renko, perfis de custos e processo de congelamento. |
| 17 · Adversarial Strategy Auditor | Cortes cronológicos, bloqueio de períodos consultados e testes causais. Auditoria independente e multiplicidade pendentes. |
| 18 · Chief Risk Officer | Restrições determinísticas aplicadas pelos replays. Política multiestratégia e estado persistente pendentes. |
| 19 · Execution Engineer | Corretora local e replays determinísticos. Fila real, preenchimento parcial e reconciliação externa pendentes. |
| 20 · Performance Intelligence | Relatórios de P&L, drawdown, custos, expectativa, sequência máxima de perdas e métricas anualizadas. Atribuição por regime e horário pendente. |

O futuro coordenador recebe sinais versionados e métricas fora da amostra. Um veto do risco resulta em `NO TRADE`. A falta de probabilidade calibrada deve resultar em campo nulo. A primeira implementação multiagente terá de demonstrar que componentes dependentes do mesmo preço deixam de contar como evidências independentes. [Arquitetura](ARCHITECTURE.md) · [Backlog](ROADMAP.md).
