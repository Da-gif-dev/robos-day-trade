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
