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
