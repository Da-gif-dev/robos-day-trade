# Robôs Day Trade

O QuantDesk inclui um torneio local para o mini-índice com nove configurações, benchmark caixa, política configurável de risco e painel offline. [Primeiro sprint e comandos](docs/QUANTDESK.md) · [Benchmark de plataformas](docs/BENCHMARK_QUANTDESK.md).

O laboratório calibra sinais de tendência, rompimento e reversão. O agente Monte Carlo compara 4.096 cenários por padrão e pode escolher ficar sem posição. Consulte [os papéis e as skills](AGENTS.md), [o protocolo de validação](docs/RESEARCH.md) e [os controles de segurança](docs/SECURITY.md).

O laboratório de WIN inclui dez [agentes inspirados nas aulas da Wall Street Invest](docs/WALL_STREET_INVEST.md) e um [replay Renko 6R por negócios](docs/RENKO_WIN.md), com regras, fontes, resultados e um roteiro de conferência no Profit.

O [diagnóstico do projeto](docs/PROJECT_AUDIT.md) vincula dados, segurança e o [roadmap priorizado](docs/ROADMAP.md). Acompanhe a [fila da playlist](docs/GUIA_REVISAO_PLAYLIST_WIN.md), o [catálogo experimental](docs/STRATEGY_CATALOG.md) e os [resultados recentes](docs/BACKTEST_RESULTS.md).

Base profissional e segura para pesquisar estratégias, executar backtests e operar em ambiente simulado. O projeto **não envia ordens reais** nesta versão.

## O que já funciona

- leitura de candles OHLCV em CSV;
- estratégia de cruzamento de médias como exemplo verificável, não como recomendação;
- corretora simulada com slippage e custos;
- limites pré-ordem: quantidade, financeiro, perda diária, símbolos e stop;
- trilha de ordens aceitas/rejeitadas;
- testes automatizados e CI no GitHub;
- skills do Codex para análise de mercado e execução segura.

## Rodar localmente

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -e .
daytrade-bot backtest --csv examples/sample_prices.csv --symbol TESTE --fast 3 --slow 5
daytrade-bot research --demo --simulations 4096 --workers 4 --verify-seed 57 --verify-seed 83 --report reports/demo.json
python -m unittest discover -s tests -v
```

Se o comando `python` não existir no PATH, selecione um runtime Python 3.11+ no Codex ou instale-o pelo site oficial.

## Barreiras para dinheiro real

O repositório contém somente `PaperBroker`. Um adaptador real só deve ser adicionado depois de definir corretora, mercado, instrumentos, conta demo, limites de perda, horários e procedimento de desligamento. Consulte [docs/RISK_POLICY.md](docs/RISK_POLICY.md) e [docs/BROKER_INTEGRATIONS.md](docs/BROKER_INTEGRATIONS.md).

> Aviso: software de trading pode perder dinheiro rapidamente. Backtest e paper trading não reproduzem integralmente liquidez, fila, latência, rejeições, custos e slippage do mercado real.
