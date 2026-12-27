# Histórico de mudanças

## Pesquisa atual

- Compilado e salvo no Editor do Profit Ultra o indicador NTSL de auditoria do rompimento da faixa de abertura em M2 e M5. A conferência dos sinais no Replay permanece pendente. [Registro](docs/QUANTDESK.md#primeira-conferência-no-editor-do-profit).

- Adicionado e diagnosticado o rompimento de congestão à tarde em M2 e M5. A comparação no histórico BTG manteve caixa. Atualizada a busca por dados autorizados e conferida a assinatura do instalador oficial do Profit. [Diagnóstico](docs/TEMPOS_GRAFICOS_WIN.md#rompimento-de-congestão-à-tarde).

- Confirmados no Profit Web o Replay do WINFUT de 28/11/2025 e a seleção dos gráficos M2, M5 e Renko 6R em simulação. Adicionada uma opção de continuidade dos tijolos Renko entre pregões do mesmo vencimento, verificada com dados sintéticos. [Registro do Replay](docs/RENKO_WIN.md#comparação-com-profit).

- Registradas as opções gratuitas de acesso ao Replay, seus limites de exportação e o fluxo para entregar controle no Profit. Adicionado o conversor de exportações autorizadas de ticks MT5 de vencimentos individuais do WIN.

- Fixado o calendário de seleção do Renko 6R em 60 pregões de WINV25/WINZ25. A ingestão e o replay reservado foram verificados com 120 sessões sintéticas em dois blocos.

- Entregue o primeiro sprint QuantDesk com especificação WIN, nove baselines, replay com veto semanal e kill switch, walk-forward, controle de multiplicidade e painel local. O diagnóstico em 1.223 pregões históricos selecionou caixa. [Resultados e comandos](docs/QUANTDESK.md).

- Comparados separadamente os filtros de M5 fechado e volume relativo no CHoCH M2. A avaliação histórica continuou selecionando caixa. Registrados o caminho documentado para vencimentos antigos no Replay e as fontes consultadas para o lote de negócios.

- Adicionados oito agentes de estrutura do WIN em M2 e M5. A seleção com 4.096 cenários ficou em caixa. Publicados o diagnóstico de custos e o mapeamento das referências do LuxAlgo e da Wall Street Invest.

- Comparadas janelas adaptativas de 120 e 240 pregões. Adicionada a conferência dos 60 pregões reservados e a derivação de M1 a partir de negócios. Publicadas notas de 31 aulas entre as posições 231 e 276.

- Comparado seletor offline por regime de abertura com seis regras fixas e caixa. A validação histórica selecionou caixa. Publicadas notas de 30 aulas entre as posições 196 e 230.

- Adicionada triagem local em lote para legendas TXT, SRT e VTT. Processadas 26 transcrições e publicados trechos revisados entre as posições 166 e 195. Atualizadas as fontes de dados para o teste de 60 sessões.

- Revisados trechos de 32 aulas nas posições 124 a 165. Adicionados o retorno ao Keltner em M2/M5 e o alinhamento de quatro médias no Renko 6R. Registrada a janela proposta de 60 pregões de 2026 para a validação final.

- Consultados 28 trechos nas posições 91 a 123. Implementados o rompimento de abertura em M2/M5 e a comparação de alinhamento 21/42/72 no Renko 6R. Registradas as fontes consultadas para pregões inéditos e o diagnóstico de abertura.

- `65281e5` registra 29 aulas consultadas, testa harami M2 e estrela M5 no histórico revisitado, e compara filtro de histograma no Renko 6R com testes sintéticos.
- A auditoria descreve a cobertura existente e mapeia os 20 papéis da mesa. O catálogo agora conserva durações e disponibilidade de legendas quando verificadas.
- Os relatórios passam a registrar expectância, sequência de perdas, Sharpe, Sortino, Calmar e elegibilidade da amostra final. A demonstração `backtest` foi preservada.
- A aprovação em candles WIN depende de declaração de período inédito, além dos critérios numéricos.

[Roadmap](docs/ROADMAP.md) · [Resultados](docs/BACKTEST_RESULTS.md).
