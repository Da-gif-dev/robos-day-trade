# Resultados quantitativos do WIN

A rodada de estrutura comparou BOS com reteste, varredura de pivô, CHoCH pós-varredura e reteste de FVG em M2 e M5, além dos dois controles. A seleção em 2023 escolheu caixa. No diagnóstico 2024–2025 reutilizado, somente CHoCH pós-varredura M2 ficou positivo sob estresse, com +R$ 477 e drawdown de 3,86%. Nenhuma regra avançou. [Método e resultados completos](WIN_ESTRUTURA_MERCADO.md).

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

## Rompimento da abertura em M2 e M5

O experimento usou 574 sessões de desenvolvimento, 230 de validação e os mesmos 419 pregões de diagnóstico até 28/11/2025. Caixa venceu na seleção. A validação em pregões inéditos segue pendente para os dois modos temporais. O Renko com MME 42 teve apenas teste sintético. [Regras completas](TEMPOS_GRAFICOS_WIN.md#rompimento-da-faixa-de-abertura) · [Fontes de dados investigadas](WIN_FONTES_INEDITAS.md).

| Regra | Custos | Op. | P&L líquido | Drawdown | Fator de lucro | Acerto | Payoff | Exposição |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Abertura M2 | Base | 270 | −R$ 1.459 | 6,25% | 0,63 | 29,63% | 1,50 | 0,86% |
| Abertura M2 | Estresse | 185 | −R$ 1.603 | 6,69% | 0,57 | 32,43% | 1,19 | 0,86% |
| Abertura M5 | Base | 239 | −R$ 676 | 3,33% | 0,85 | 35,56% | 1,53 | 1,39% |
| Abertura M5 | Estresse | 184 | −R$ 736 | 3,76% | 0,82 | 39,67% | 1,25 | 1,38% |

Sob estresse, a expectância por operação foi de −R$ 8,66 em M2 e −R$ 4,00 em M5. Os intervalos empíricos de 95% para o P&L por sessão foram de −R$ 6,19 a −R$ 1,50 em M2 e de −R$ 4,80 a R$ 1,22 em M5.

## Retorno ao centro do Keltner

A rodada comparou o retorno ao centro do Keltner em 574 pregões de desenvolvimento, 230 de validação e 419 de diagnóstico já consultados até 28/11/2025. O Monte Carlo selecionou caixa. As duas regras ficaram abaixo de zero nos dois perfis de custo. O alinhamento de quatro médias em Renko teve teste sintético. [Regra M2/M5](TEMPOS_GRAFICOS_WIN.md#retorno-ao-centro-do-keltner) · [Regra Renko](RENKO_WIN.md).

| Regra | Custos | Operações | P&L líquido | Expectância | Drawdown | Fator de lucro | Acerto |
|---|---|---:|---:|---:|---:|---:|---:|
| Keltner M2 | Base | 552 | −R$ 1.320 | −R$ 2,39 | 6,24% | 0,70 | 13,41% |
| Keltner M2 | Estresse | 389 | −R$ 2.219 | −R$ 5,70 | 8,99% | 0,53 | 19,54% |
| Keltner M5 | Base | 126 | −R$ 503 | −R$ 3,99 | 2,23% | 0,64 | 14,29% |
| Keltner M5 | Estresse | 86 | −R$ 634 | −R$ 7,37 | 2,61% | 0,52 | 15,12% |

## Seleção de estratégias por regime da abertura

O replay comparou três políticas aprendidas, seis regras fixas e caixa. O recorte conhecido de 419 pregões produziu −R$ 464 sob estresse para a política de média por regime e −R$ 476 para a conservadora. Caixa já havia sido selecionado na validação de 2023. [Método e resultados](WIN_POLITICA_ABERTURA.md).

## Seletor por janelas recentes

A janela de 120 pregões ganhou R$ 66 líquidos com custos base e perdeu R$ 349 com custos sob estresse no diagnóstico de 419 pregões já consultados. A janela de 240 perdeu R$ 64 sob estresse em apenas cinco operações. Ambas falharam primeiro na validação cronológica de 2023, que selecionou caixa. [Método e resultados](WIN_POLITICA_ABERTURA.md#janelas-móveis-de-120-e-240-pregões).
