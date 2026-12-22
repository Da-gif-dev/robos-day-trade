# WIN · seleção de estratégia após a abertura

Um bandit contextual de decisão única escolhe uma ação por pregão às 09h30, usando os 30 candles M1 encerrados. O contexto combina direção líquida e eficiência do movimento, medida pelo deslocamento líquido dividido pelo caminho dos fechamentos. Eficiência abaixo de 0,25 ou deslocamento nulo classifica o período como lateral. A metodologia segue um problema de decisão alimentado por recompensas de replay histórico. [Referência de aprendizado offline](https://arxiv.org/abs/2005.01643).

As ações possíveis são caixa, pullback Atom M2, pivô Masuda M5, rompimento de abertura M2 e M5 e retorno ao Keltner M2 e M5. O replay de cada ação no treino começa com o mesmo caixa inicial e mede P&L líquido diário sob estresse. Na simulação cronológica da política, o saldo é carregado de um dia para o outro e as mesmas regras de risco e custos atuam sobre a estratégia escolhida. Gatilhos anteriores a 09h30 são descartados.

A comparação inclui média global, média por regime e média por regime penalizada por um erro-padrão amostral simples. A penalidade ordena as ações e tem caráter heurístico. Regimes com menos de 30 sessões ou sem pontuação positiva retornam caixa. A seleção usa os critérios do WIN na validação e, se mais de uma política passar, compara o P&L sob estresse. A aprovação depende dos mesmos critérios na amostra final declarada inédita. [Protocolo](RESEARCH.md#elegibilidade-e-métricas-adicionais) · [Critérios](../src/daytrade_bot/win_research.py).

## Diagnóstico no histórico já disponível

A base BTG-ATS-A26 forneceu 574 pregões de desenvolvimento entre 2020 e 2022, com 90 aberturas de alta, 111 de baixa e 373 laterais. Houve 230 pregões de validação em 2023 e 419 de diagnóstico já consultados entre 02/01/2024 e 28/11/2025. **Caixa venceu na validação.** O resultado final permanece em pesquisa. [Dados BTG](https://alphalab.btgpactual.com/datasets/publication:7a74b3ae-90e0-4393-b1e0-01e61c0bedba).

| Política ou controle | P&L estresse na validação | P&L base no diagnóstico | P&L estresse no diagnóstico | Operações estresse | Drawdown estresse | Fator de lucro estresse |
|---|---:|---:|---:|---:|---:|---:|
| Caixa e média global | R$ 0 | R$ 0 | R$ 0 | 0 | 0,00% | — |
| Média por regime | −R$ 290 | −R$ 289 | −R$ 464 | 40 | 1,88% | 0,45 |
| Conservadora por regime | −R$ 273 | −R$ 389 | −R$ 476 | 28 | 1,93% | 0,28 |
| Pullback Atom M2 fixo | −R$ 2.030 | −R$ 5.658 | −R$ 4.107 | 543 | 16,84% | 0,66 |
| Pivô Masuda M5 fixo | −R$ 732 | −R$ 1.725 | −R$ 2.345 | 155 | 9,88% | 0,34 |
| Abertura M2 fixa | −R$ 794 | −R$ 1.459 | −R$ 1.603 | 185 | 6,69% | 0,57 |
| Abertura M5 fixa | −R$ 383 | −R$ 676 | −R$ 736 | 184 | 3,76% | 0,83 |
| Keltner M2 fixo | −R$ 1.301 | −R$ 1.320 | −R$ 2.219 | 389 | 8,99% | 0,53 |
| Keltner M5 fixo | −R$ 283 | −R$ 503 | −R$ 634 | 86 | 2,61% | 0,52 |

A política de média por regime escolheu Keltner M5 em alta, pivô Masuda M5 em baixa e caixa na lateralização. No diagnóstico sob estresse, o Keltner produziu +R$ 12 nas aberturas de alta, depois de −R$ 17 na validação do mesmo regime. O pivô perdeu R$ 476 nas aberturas de baixa do diagnóstico. O intervalo empírico de 95% para o P&L diário sob estresse da política por regime ficou entre −R$ 2,09 e −R$ 0,22. A taxa de acerto foi 25%, o payoff 1,35 e a exposição 0,55% das barras. A versão conservadora ficou em caixa em 329 dos 419 dias, teve acerto de 21,43%, payoff 1,04 e exposição de 0,34%.

Os controles operam sob o mesmo ponto de decisão das políticas. O Renko 6R precisa de negócios em ordem e fica fora deste experimento de candles. A próxima amostra exige os arquivos autorizados dos 60 pregões especificados. [Dados pendentes](WIN_FONTES_INEDITAS.md#janela-de-60-pregões-para-aquisição) · [Renko](RENKO_WIN.md).

## Reproduzir com arquivos M1 normalizados

```powershell
$env:PYTHONPATH = 'src'
python -m daytrade_bot.win_policy --csv data/win-m1-desenvolvimento.csv --csv data/win-m1-validacao.csv --csv data/win-m1-final.csv --source 'Exportação autorizada' --price-basis 'Contratos individuais sem ajuste' --validation-start 2023-01-01 --holdout-start 2026-01-02 --fresh-after 2025-11-28 --report reports/win-politica-nova.json
```

As datas do comando correspondem ao recorte proposto, condicionado à cobertura dos três arquivos. Use pelo menos 60 sessões completas em cada bloco e audite a licença, o calendário e a data de corte. O arquivo complementar `.selection.json` registra as regras e a seleção antes de preparar o teste. [Especificação de dados](MARKET_DATA_SPEC.md).

## Janelas móveis de 120 e 240 pregões

O modo `--adaptive` usa o mesmo contexto de abertura, as mesmas seis ações e os mesmos custos de execução. São comparadas janelas de 120 e 240 sessões completas. A ação requer pelo menos 20 observações do regime na janela e pontuação líquida positiva após a penalidade de um erro-padrão amostral. A pontuação é recalculada com recompensas de replay disponíveis após o fechamento de cada dia. O mecanismo reutiliza o princípio de memória recente para ambientes não estacionários. [Garivier e Moulines](https://arxiv.org/abs/0805.3415).

A regra, o tamanho da janela e a seleção ficam gravados antes de preparar o bloco final. Na simulação com atualização diária, as recompensas de uma sessão do bloco final só entram após seu fechamento e podem afetar sessões posteriores. Os retornos contrafactuais vêm dos seis replays sob estresse. As ordens simuladas da política usam uma ação por sessão e carregam saldo entre os dias do bloco.

| Método | P&L base em 2023 | P&L estresse em 2023 | P&L base no diagnóstico | P&L estresse no diagnóstico | Operações estresse | Drawdown estresse | Fator de lucro estresse |
|---|---:|---:|---:|---:|---:|---:|---:|
| Caixa | R$ 0 | R$ 0 | R$ 0 | R$ 0 | 0 | 0% | — |
| Média por regime congelada | −R$ 266 | −R$ 290 | −R$ 289 | −R$ 464 | 40 | 1,88% | 0,45 |
| Janela de 120 sessões | −R$ 435 | −R$ 498 | +R$ 66 | −R$ 349 | 38 | 1,62% | 0,55 |
| Janela de 240 sessões | −R$ 93 | −R$ 152 | −R$ 36 | −R$ 64 | 5 | 0,48% | 0,58 |

No diagnóstico sob estresse, a janela de 120 teve 36,84% de acerto, payoff 0,95 e exposição de 0,27%. Seu intervalo empírico de P&L por sessão foi de −R$ 2,07 a +R$ 0,30. A janela de 240 teve 20% de acerto, payoff 2,33 e exposição de 0,02%. O recorte final de 419 pregões já havia sido consultado. Caixa venceu na validação de 230 pregões em 2023. Nenhuma política avançou.
