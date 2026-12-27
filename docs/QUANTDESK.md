# QuantDesk · primeiro sprint WIN

## Auditoria antes das mudanças

O inventário partiu do commit `5fc3e81`, com 63 testes aprovados. O projeto já tinha leitores OHLCV e de negócios, corretora paper local, pesquisas cronológicas, Monte Carlo e replays WIN em candles e Renko. O catálogo e a fila de aulas já tinham proveniência. Ainda faltavam especificação reunida do instrumento, política semanal configurável, comparação de baselines sob o mesmo motor e dashboard. O replay Renko usa negócios e a demonstração genérica usa outro conjunto de hipóteses. Ambos seguem disponíveis pelos seus comandos. [Auditoria anterior](PROJECT_AUDIT.md).

## Entrega verificável

| Componente | Implementação e output |
|---|---|
| Instrumento | WIN em BRL, grade de cinco pontos e R$ 0,20 por ponto. A janela de pesquisa 09h–17h é distinta da sessão integral da B3. O contrato individual e a rolagem vêm da proveniência. [InstrumentSpec](../src/daytrade_bot/instruments.py) · [B3](https://www.b3.com.br/pt_br/produtos-e-servicos/negociacao/renda-variavel/futuro-mini-de-ibovespa.htm). |
| Scanner e detector | CSV M1 com fuso, grade, sessões completas e hash. O regime de abertura usa os primeiros 30 minutos fechados e eficiência direcional de 0,25. Regimes são registrados para atribuição de desempenho. [Ingestão](MARKET_DATA_SPEC.md) · [Motor](../src/daytrade_bot/quantdesk.py). |
| Agentes de sinal | Cruzamento MME 9/21 ou 12/26, retorno às bandas, rompimento da faixa inicial, reteste VWAP, falha de rompimento na abertura, aceleração de seis candles e duas versões de expansão ATR. Nove configurações de sete famílias. Todos os sinais esperam candles fechados em M2 ou M5. [Regras em código](../src/daytrade_bot/strategies/win_baselines.py). |
| Seleção e avaliação | Nove candidatas contra caixa, com capital, sessões e custos comuns. Desenvolvimento, validação e bloco final têm pelo menos 60 sessões cada. A seleção usa 4.096 cenários por blocos, P05 positivo, P&L líquido positivo e pelo menos 30 operações por perfil nos blocos anteriores. A validação sob estresse exige limite unilateral positivo com Bonferroni sobre as nove tentativas. O controle vale para este conjunto, sem abranger todo o histórico de pesquisas do projeto. [Avaliador](../src/daytrade_bot/quantdesk.py). |
| Walk-forward e sensibilidade | Três janelas cronológicas de validação. Em cada uma, o comparador usa só P&L líquido anterior à janela e escolhe o melhor entre os piores P&Ls dos dois perfis, incluindo caixa. O replay percorre a sequência escolhida com continuidade do saldo. É uma comparação auxiliar. A sensibilidade reporta pares de médias e múltiplos de ATR. |
| Governador e execução | Um contrato virtual e, inicialmente, uma posição por vez. Stop obrigatório nas hipóteses, limites configuráveis por operação, dia, semana, nocional, caixa e margem virtual. O kill switch bloqueia entradas, o replay cancela gatilho invalidado e reconcilia posição e P&L ao encerrar o pregão. O motor rejeita modos externos. [Política configurável](../config/quantdesk.toml) · [Veto](../src/daytrade_bot/win_risk.py) · [Replay](../src/daytrade_bot/win_replay.py). |
| Auditoria e dashboard | A seleção é escrita antes de preparar o bloco final. O JSON registra os perfis, os parâmetros, as janelas, P&L por mês e regime, métricas e os negócios simulados no recorte final. O HTML local mostra curva, ranking, operações, risco e proveniência. O painel indica quando os dados são sintéticos e o estado do paper. [Gerador do painel](../src/daytrade_bot/desk_dashboard.py). |

O cenário base aplica um tick de spread adverso por lado, R$ 0,35 de corretagem e R$ 0,15 de emolumentos por lado. O estresse acrescenta um tick de deslizamento e um minuto de atraso e usa R$ 0,70 e R$ 0,30. Esses valores são premissas fixas da pesquisa. A margem virtual inicial está desativada, com piso de patrimônio de R$ 5.000. As entradas têm limite semanal padrão de R$ 750, e um gap pode superar a perda planejada. O drawdown usa marcações adversas e realizadas do replay M1. Preenchimento parcial, fila, margem da corretora e liquidação intradiária exigem outra camada e dados apropriados. [Política de risco](SECURITY.md).

O agente de fluxo ficou bloqueado por falta de negócios com lado agressor e eventos de livro. A inteligência macro ficou bloqueada enquanto não houver fonte com horário original e versões de publicação. O livro, o calendário de feriados completo na aplicação, a reconciliação com servidor, o watchdog e a correlação de carteira ficam para as etapas de dados e de execução externa. O campeonato do sprint mantém caixa como incumbente e compara os desafiantes em paralelo sem promover automaticamente. [Fontes de dados](WIN_FONTES_INEDITAS.md) · [Integrações](BROKER_INTEGRATIONS.md).

## Resultado histórico

O arquivo BTG-ATS-A26 fornecido para pesquisa local teve 1.223 sessões com cobertura. Foram 574 de desenvolvimento em 2020–2022, 230 de validação em 2023 e 419 no diagnóstico de 02/01/2024 a 28/11/2025. A seleção e cada fold do walk-forward ficaram em caixa. Nenhum teste usou os 60 pregões inéditos de 2026. [Fonte do arquivo](https://alphalab.btgpactual.com/datasets/publication:7a74b3ae-90e0-4393-b1e0-01e61c0bedba).

| Regra | P05 na validação | P&L sob estresse em 2023 | P&L base em 2024–25 | P&L sob estresse em 2024–25 | Operações sob estresse no diagnóstico |
|---|---:|---:|---:|---:|---:|
| Caixa | 0,00 | R$ 0 | R$ 0 | R$ 0 | 0 |
| Expansão 2,0 ATR | −9,63 | +R$ 53 | −R$ 1.631 | −R$ 1.640 | 92 |
| Reteste da VWAP | −9,75 | −R$ 740 | −R$ 330 | −R$ 213 | 56 |
| Rompimento de abertura | −12,45 | −R$ 794 | −R$ 1.459 | −R$ 1.603 | 185 |
| Aceleração de seis candles | −19,13 | −R$ 525 | −R$ 3.524 | −R$ 4.206 | 421 |
| Expansão 1,5 ATR | −27,00 | −R$ 1.589 | −R$ 3.410 | −R$ 3.654 | 313 |
| Falha de rompimento na abertura | −27,38 | −R$ 2.001 | −R$ 2.100 | −R$ 4.429 | 432 |
| MME 12/26 | −28,40 | −R$ 2.569 | −R$ 4.027 | −R$ 5.064 | 525 |
| Retorno às bandas | −30,45 | −R$ 2.680 | −R$ 1.684 | −R$ 3.395 | 606 |
| MME 9/21 | −34,57 | −R$ 3.020 | −R$ 5.167 | −R$ 6.801 | 706 |

O reteste VWAP teve fator de lucro 0,85 e drawdown de 2,58% no diagnóstico sob estresse. O maior P05 entre as regras ativas foi da expansão 2,0 ATR, ainda negativo. Seu limite corrigido em 2023 foi de −R$ 7,55 diários. Os dois pares de sensibilidade ficaram sem aprovação conjunta nos dois perfis. O resultado é `research_only`. A rodada sintética de semente 42 exercitou o caminho de seleção ativa e permanece explicitamente sintética.

Os JSONs locais são `reports/quantdesk-win-historico.json` e `reports/quantdesk-win-demo.json`. O SHA-256 histórico é `d9b5f56ed7d9b5aa1aeb4f7efe0ee8704a0f65dbccfaf239579487cc5a32b14e`, e o da seleção é `e99aad07c068bfa0e6295247dc542a81e45ea17cd7c50534a8811a51187dd93f`. O loader local usou o arquivo BTG SHA-256 `dc9a661df39efa85de1032d71cc2a8cca1a4a8626ac8698bb974a829337a4e23`, verificando cobertura e excluindo trocas observadas de vencimento. Os relatórios detalhados e os dados ficaram no workspace local.

## Executar

Os comandos abaixo usam a biblioteca padrão do Python. Escolha nomes novos para os artefatos em cada rodada. Abra o HTML gerado localmente no navegador.

```powershell
$env:PYTHONPATH = 'src'
python -m daytrade_bot.quantdesk --demo --risk config/quantdesk.toml `
  --report reports/minha-demo.json
python -m daytrade_bot.desk_dashboard --report reports/minha-demo.json --html reports/minha-demo.html
python -m unittest discover -s tests
```

Forneça arquivos M1 em ordem, com fonte, licença de uso e convenção de preços explícitas. Divida lotes grandes em arquivos cronológicos. Quando houver um lote verdadeiramente reservado após a última data consultada, passe essa data em `--fresh-after`. O comando ainda classifica esse estágio em candles como triagem.

```powershell
python -m daytrade_bot.quantdesk --csv data/win-parte-1.csv --csv data/win-parte-2.csv `
  --source 'Nome da fonte' --license 'Descrição da licença de pesquisa' `
  --price-basis 'WIN por vencimento com preços sem ajuste' `
  --validation-start 2023-01-01 --holdout-start 2024-01-01 `
  --report reports/meu-diagnostico.json
python -m daytrade_bot.desk_dashboard --report reports/meu-diagnostico.json --html reports/meu-diagnostico.html
```

## Etapas seguintes

1. Ingerir a lista reservada de WING26 e WINJ26 com preço sem ajuste, timestamp, quantidade, ordem dos negócios e licença. Obter também um bloco anterior de negócios para selecionar a configuração Renko. A comparação confirmatória depende desses dados e da conferência da sequência de execução. [Plano de aquisição](WIN_FONTES_INEDITAS.md#janela-de-60-pregões-para-aquisição).
2. Conferir um adaptador de simulação de cada vez, começando pelo Profit quando houver editor, Replay e conta simulada acessíveis. Porta NTSL/MQL5 requer teste de paridade e reconciliação. Sem credenciais de operação real. [Benchmarking](BENCHMARK_QUANTDESK.md).
3. Obter dados macro com relógio de divulgação e dados de fluxo com agressor verificável. Ampliar a grade de sensibilidade e o registro de tentativas antes de outra avaliação final. A confirmação exige amostra inédita, custos robustos, auditoria independente e forward simulado.
4. Expandir na ordem WDO, Forex simulado, índices internacionais e cripto. Cada novo instrumento recebe sessão, custos, regras e validação próprios. Modelos de RL ficam condicionados à aprovação de baselines simples.

## Primeira conferência no Editor do Profit

O Profit Ultra Desktop 5.0.4.51 abriu com a licença de teste e a conta Simulador visível. O Editor compilou e salvou o indicador [QuantDesk_WIN_OR_Auditoria](../integrations/profit/QuantDesk_WIN_OR_Auditoria.ntsl). O indicador lê o candle anterior fechado e exige que a faixa das 09h às 09h30 esteja completa. Em M2 ou M5, registra a faixa, o gatilho e o stop do primeiro fechamento fora dela até 11h. A configuração padrão usa 28/11/2025. O indicador só plota valores e registra diagnósticos. A simulação de preenchimento, o risco e o P&L seguem no motor local.

O Replay Desktop foi aberto. A conferência dos valores no Replay e a comparação com o motor local ficaram pendentes após a interrupção do controle da janela. Os 60 pregões de 2026 continuaram reservados. [Fluxo oficial de teste no Replay](https://ajuda.nelogica.com.br/hc/pt-br/articles/4403767553947-Testando-estrat%C3%A9gias-no-Replay-de-Mercado).
