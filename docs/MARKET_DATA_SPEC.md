# Dados e contrato WIN

O contrato futuro negociável tem código WIN com vencimento. Cada ponto vale R$ 0,20 por contrato, em passos de cinco pontos, equivalentes a R$ 1 por tick. A especificação prevê vencimentos nos meses pares, com exceções que a B3 pode autorizar. A data regular é a quarta mais próxima do dia 15, sujeita às regras de sessão da bolsa. [Contrato WIN](https://www.b3.com.br/pt_br/produtos-e-servicos/negociacao/renda-variavel/futuro-mini-de-ibovespa.htm) · [Calendário B3 2026](https://www.b3.com.br/pt_br/noticias/calendario-de-negociacao-da-b3-confira-o-funcionamento-da-bolsa-em-2026.htm).

| Uso | Entrada atual | Limitação |
|---|---|---|
| WIN M2/M5 | CSV M1 com `timestamp,open,high,low,close,volume`. O horário marca a abertura. O replay agrega candles fechados e executa na resolução original. | O CSV da CLI WIN não traz o vencimento por linha. O exportador precisa mapear contrato, rolagem e unidade de volume na proveniência. |
| Renko 6R | `timestamp,symbol,price,quantity`, com offset explícito, WIN com vencimento e sequência original dos negócios. | Falta livro e posição na fila. Trades com timestamp igual conservam a ordem de chegada no lote. |
| Fluxo, perfil e livro | Dados futuros devem preservar sequência, preço, volume, identificação do evento, lado quando conhecido e tempos de bolsa e recepção. | Agressão sem campo identificado fica desconhecida. Volume Profile por preço exige negócios efetivamente atribuídos àquele preço. |
| Macro e intermercado | Fonte, instante de divulgação, disponibilidade, versão histórica e fuso por entrada. | Valor revisado de hoje introduz informação futura quando usado em decisões passadas. |

A janela do replay em candles é 09h–17h no horário de Brasília. Ela é uma janela de pesquisa e deve ser conferida em datas especiais. Para histórico longo, normalizar datas no fuso `America/Sao_Paulo` antes de aplicar o offset fixo de cada lote. Registrar cada exclusão, calendário, ajuste, política de rolagem, parâmetros de custo e contrato negociado. Séries contínuas ajustadas servem para análise. Preço executável deve vir do vencimento individual.

Dados brutos ficam em `data/`. Registre data de aquisição, fornecedor, licença, hash, schema e contrato. A grade de taxas, a margem e a tributação dependem do contexto operacional e estão fora dos perfis de custo desta simulação. [Proveniência e limites](SECURITY.md) · [Integrações](BROKER_INTEGRATIONS.md).
