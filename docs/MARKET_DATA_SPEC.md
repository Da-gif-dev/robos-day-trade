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

## Verificar os 60 pregões reservados

O validador espera WING26 de 02/01 a 13/02 e WINJ26 de 19/02 a 31/03 de 2026 nas sessões regulares do recorte. A janela de 09h–17h precisa ter ao menos um negócio por minuto. A abertura e o fechamento de cada minuto seguem a ordem original dos negócios e o volume soma as quantidades em contratos. O JSON registra datas, contagens e hashes. [Calendário e contratos](WIN_FONTES_INEDITAS.md#janela-de-60-pregões-para-aquisição).

```powershell
$env:PYTHONPATH = 'src'
python -m daytrade_bot.win_intake --csv data/wing26-trades.csv --csv data/winj26-trades.csv --source 'Fornecedor e licença de pesquisa' --m1 data/win-2026q1-m1.csv > reports/win-verificacao-60.json
```

Passe os arquivos em ordem. Divida os arquivos maiores que 256 MiB em partes cronológicas com cabeçalho. O M1 alimenta os replays de 2 e 5 minutos. Os arquivos de negócios alimentam o Renko 6R. A presença de todos os minutos comprova cobertura da grade, enquanto a completude dos negócios e a licença dependem da proveniência. Os blocos anteriores de desenvolvimento e validação continuam necessários.

Para a seleção do Renko 6R há um segundo bloco fixado em WINV25 e WINZ25 de 05/09 a 28/11/2025. Use `--plan` para exportar as datas e os contratos esperados de cada bloco. A saída de importação separa o bloco anterior do reservado e inclui os hashes de ambos os formatos. [Plano de aquisição](WIN_FONTES_INEDITAS.md#plano-de-aquisição-para-o-renko-6r).

```powershell
python -m daytrade_bot.win_intake --block renko-prior --plan
python -m daytrade_bot.win_intake --block confirmation --plan
python -m daytrade_bot.win_intake --block renko-prior `
  --csv data/winv25-trades.csv --csv data/winz25-trades.csv `
  --source 'Fornecedor e licença de pesquisa' --m1 data/win-renko-prior-m1.csv
```

## Importar uma exportação autorizada do MT5

Com uma conta de simulação licenciada para os negócios da B3, a exportação oficial fica em **Observação do Mercado › Símbolos › Ticks**. Selecione o código do vencimento e o intervalo. Requisite a série e exporte o arquivo para uso no QuantDesk se a licença autorizar a análise local. Confirme com a corretora o offset UTC usado na exportação. O arquivo deve ter os campos `DATE`, `TIME`, `BID`, `ASK`, `LAST`, `VOLUME` e `FLAGS`. [MetaTrader 5, exportação e flags](https://www.metatrader5.com/pt/terminal/help/trading/market_watch).

```powershell
python -m daytrade_bot.win_mt5_export --input data/wing26-export.csv `
  --output data/wing26-trades.csv --symbol WING26 --utc-offset-minutes=-180 `
  --source 'Servidor da corretora em simulação' --license 'Permissão para pesquisa local'
```

O valor −180 é um exemplo para timestamps já em horário de Brasília. Converta separadamente cada vencimento e cada trecho com offset constante. O conversor grava apenas negócios identificados pelas flags, exige preço e volume de cada execução, preserva a ordem nos empates e emite um JSON de proveniência com o hash da origem. Registros de cotação Bid/Ask são descartados. Use `win_intake` para conferir a cobertura dos blocos. O conversor não certifica os direitos declarados nem a completude dos negócios enviados pela corretora.
