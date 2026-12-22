# Arquitetura

```text
CSV/Feed -> validação de candles -> estratégia -> intenção de ordem
                                                |
                                                v
                                      gerenciador de risco
                                                |
                                 aceita --------+-------- rejeita/loga
                                   |
                                   v
                            adaptador de broker
                                   |
                         fills, posições, reconciliação
```

Estratégias nunca chamam uma corretora diretamente. Elas produzem uma intenção, que passa por limites independentes. O `PaperBroker` é o único adaptador disponível nesta versão.

O fluxo de pesquisa tem dois caminhos. O replay temporal agrega candles M1, calcula sinais em barras fechadas e simula custos e invalidação na resolução M1. O replay Renko forma tijolos pela sequência de negócios e avalia as ordens a cada negócio. Os avaliadores mantêm as comparações e critérios no próprio ambiente de replay. [Especificação de dados](MARKET_DATA_SPEC.md) · [Papéis da mesa](TRADING_AGENTS.md).

A fila de pesquisa recebe metadados, fontes e anotações e gera hipóteses versionadas. O código de sinais recebe dados de mercado validados e parâmetros congelados. Um futuro dashboard poderá ler artefatos de auditoria sem acesso a funções de ordem. Os rótulos histórico, replay e paper precisam acompanhar o dado até a interface. [Roadmap](ROADMAP.md).
