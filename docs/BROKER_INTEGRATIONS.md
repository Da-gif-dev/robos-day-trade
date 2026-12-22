# Integrações de corretora

O adaptador será escolhido depois que mercado e corretora forem informados.

| Opção | Uso típico | Ambiente seguro inicial | Observação |
|---|---|---|---|
| MetaTrader 5 | Forex, CFDs e corretoras que oferecem MT5; pode variar por instituição | conta demo | Python conversa com o terminal MT5 instalado; disponibilidade de B3 depende da corretora |
| Interactive Brokers TWS API | mercados globais e conta IBKR | paper account | requer TWS/IB Gateway; a documentação recomenda testar em paper |
| Alpaca Trading API | ações/cripto suportadas nos EUA | paper API | credenciais e domínio são separados do ambiente live |
| Binance Spot Testnet | cripto spot | testnet | não cobre B3; regras e disponibilidade mudam |

Fontes oficiais:

- MetaTrader 5 Python: https://www.mql5.com/en/docs/python_metatrader5
- Interactive Brokers TWS API: https://interactivebrokers.github.io/tws-api/introduction.html
- Alpaca paper trading: https://docs.alpaca.markets/docs/paper-trading
- Binance Spot Testnet: https://developers.binance.com/docs/binance-spot-api-docs/testnet

Nunca reutilize credenciais live em testes. Segredos ficam fora do Git e devem vir de um cofre ou variável de ambiente.

## Dados e ferramentas de pesquisa

| Fonte | Situação verificada |
|---|---|
| B3 | Especificação oficial do contrato e calendário públicos. O Hub restringe coleta automatizada. Dados históricos de negociação para ingestão dependem de acesso e licença adequados. [Hub B3](https://b3.com.br/pt_br/dados/hub-de-dados-publicos/). |
| Nelogica | Replay e exportação intraday e negócio a negócio são ofertas documentadas. A sessão atual de Profit Web está no login. Compare formato, janela e permissão antes do uso. [Replay](https://ajuda.nelogica.com.br/hc/pt-br/articles/360043469772-Replay-de-Mercado) · [Base histórica](https://ajuda.nelogica.com.br/hc/pt-br/articles/11169074066715-Introdu%C3%A7%C3%A3o-ao-produto-Base-Hist%C3%B3rica-de-Dados). |
| MT5 | A API de ticks consulta o terminal instalado. A profundidade do WIN depende de disponibilidade na corretora e no contrato. [API MetaTrader 5](https://www.mql5.com/en/docs/python_metatrader5/mt5copyticksrange_py). |
| BCB, IBGE e FRED/ALFRED | Fontes de séries e calendário para pesquisa macro. Guarde versão, hora efetiva e hora em que cada observação ficou disponível. [BCB](https://dadosabertos.bcb.gov.br/) · [IBGE](https://www.ibge.gov.br/estatisticas/economicas/precos-e-custos/9256-indice-nacional-de-precos-ao-consumidor-amplo.html?t=calendario) · [FRED/ALFRED](https://fred.stlouisfed.org/docs/api/fred/realtime_period.html). |
| GitHub e MCPs | GitHub registra versões, código e CI. Ferramentas de pesquisa ajudam a ler documentação e vídeos. O caminho de execução simulada usa somente a biblioteca padrão. |

DuckDB e Parquet atendem ao diagnóstico local em lotes. Arrow, Polars, NumPy e Numba entram em avaliação quando houver perfil de memória ou CPU medido. PostgreSQL, TimescaleDB e Redis dependem de carga e persistência de eventos. VectorBT, NautilusTrader, MLflow e Optuna exigem comparação com a execução e o registro atuais. FastAPI, OpenTelemetry, Prometheus e Grafana são opções para dashboards de leitura e telemetria futura. Nenhuma dependência adicional foi necessária no runtime.
