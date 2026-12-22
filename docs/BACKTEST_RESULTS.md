# Resultados quantitativos do WIN

O checkpoint `65281e5` registra o experimento de reversões. A réplica com métricas ampliadas manteve as mesmas regras, dois perfis de custos e 4.096 cenários. Foram 574 sessões de desenvolvimento em 2020–2022, 230 de validação em 2023 e 419 de diagnóstico de 02/01/2024 a 28/11/2025. Caixa venceu na seleção. O período final recebe `previously_seen`. [Fonte BTG](https://alphalab.btgpactual.com/datasets/publication:7a74b3ae-90e0-4393-b1e0-01e61c0bedba).

| Regra | Custos | Op. | Líquido | Expectância por operação | Sequência de perdas | Sharpe | Sortino | Calmar | Faixa de 95% do P&L por sessão |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Harami M2 | Base | 240 | −R$ 101 | −R$ 0,42 | 8 | −0,14 | −0,22 | −0,10 | −R$ 2,69 a R$ 2,40 |
| Harami M2 | Estresse | 201 | −R$ 437 | −R$ 2,17 | 7 | −0,60 | −0,89 | −0,33 | −R$ 3,52 a R$ 1,54 |
| Estrela M5 | Base | 492 | −R$ 1.753 | −R$ 3,56 | 10 | −1,12 | −1,55 | −0,44 | −R$ 9,23 a R$ 0,90 |
| Estrela M5 | Estresse | 446 | −R$ 1.940 | −R$ 4,35 | 9 | −1,20 | −1,67 | −0,50 | −R$ 9,96 a R$ 0,59 |

Drawdown, fator de lucro, taxa de acerto, payoff e exposição de cada perfil constam da [comparação M2/M5](TEMPOS_GRAFICOS_WIN.md#harami-m2-e-estrela-m5). Os intervalos usam bootstrap empírico por blocos. MAE/MFE, slippage realizado, risco estimado de ruína e atribuição por regime ainda não são publicados por esse relatório.

O Renko 6R com histograma passou nos testes de comportamento com dados sintéticos. A amostra gratuita da NegocIA observada em dezembro de 2026 contém WDO de 27/11/2026. O Profit Web apresentou login e nenhum novo arquivo do WIN apareceu no workspace. A validação do WIN em pregões inéditos aguarda acesso. [Replay da Nelogica](https://ajuda.nelogica.com.br/hc/pt-br/articles/360043469772-Replay-de-Mercado) · [Amostra da NegocIA](https://negociab3.com.br/ticks/).

O registro do torneio usa os estados `Research`, `Candidate`, `Backtested`, `Rejected`, `Paper Trading`, `Champion`, `Challenger` e `Suspended` como estágios documentais. Neste lote, as duas variantes em candles ficaram em `Rejected` no diagnóstico e o histograma permanece em `Research`. O código registra `research_only` para o lote. Falta versionar transições e atribuir um Champion após validação independente.
