# Auditoria do laboratório WIN

O checkpoint anterior às mudanças do Master Prompt é `65281e5`. O laboratório é Python 3.11+, usa biblioteca padrão no runtime e oferece a demonstração, a pesquisa genérica, a pesquisa WIN em candles e o Renko negócio a negócio. O DuckDB foi usado por um utilitário local para ler o arquivo BTG. O SQLite guarda a fila de revisão local. O GitHub recebe código, notas e catálogo. A CI usa Windows e Ubuntu.

| Área | Implementado e verificado no projeto | Lacuna que afeta a próxima etapa |
|---|---|---|
| Conteúdo | Catálogo de 1.419 posições, 246 com trechos revisados, fila persistente e janelas registradas no lote mais recente | 1.070 posições com link aguardam primeira análise, sete estão sem legenda e 96 estão sem link público. Nenhum item teve cobertura integral registrada. Ficaram pendentes as posições 254, 263 e 264 deste lote. As aulas seguintes começam em 277. |
| Dados | Validação de schema, fuso, sequência, limites de leitura e hash. Replay WIN M1 e Renko com prints ordenados | O BTG disponível termina em 28/11/2025. A amostra gratuita examinada da NegocIA contém WDO. O Profit Web nesta sessão abre no login. Livro, agressão, notícias com hora e séries cruzadas sincronizadas dependem de fontes próprias. |
| Estratégias | Dez famílias da playlist, variantes em M2/M5 e Renko 6R independentes | Falta validação fora da amostra inédita e comparação de execução com Profit. O caso recente de M2/M5 manteve caixa. |
| Avaliação | Desenvolvimento, validação, congelamento e período final. Monte Carlo por blocos, custos base e estresse | Faltam sensibilidade formal para os padrões novos, matriz de tentativas, auditoria de multiplicidade e MAE/MFE por caminho. |
| Risco | Regras por entrada, por dia, por tamanho e nocional. Encerramento ao fim da janela e veto por caixa insuficiente | A demonstração, o replay genérico e os dois replays WIN têm políticas próprias. Limites semanais e de carteira, kill switch persistente e reconciliação externa aguardam uma política comum para paper. |
| Operação | Corretora paper local e arquivos de relatório imutáveis por execução | Sem adaptador externo, dashboard, armazenamento persistente de estado de ordens ou conectores macro em execução. |

O replay M1 usa OHLC e uma ordem conservadora nas situações ambíguas. O replay Renko usa negócios, limita preenchimentos e aproxima fila com penetração. Os dois têm modelos de execução distintos. Reusar candles M1 para M2/M5 preserva sua ordem entre minutos e perde a ordem interna de cada minuto. [Dados de mercado](MARKET_DATA_SPEC.md) · [Protocolo](RESEARCH.md).

Os riscos de maior impacto são contaminação do teste final, mudança de vencimento dentro da sessão, comparação de resultados com modelos diferentes, múltiplas tentativas e interpretação de material externo como instrução de execução. O risco financeiro também depende de gaps que ultrapassam a distância planejada do stop. [Controles](SECURITY.md) · [Política de risco](RISK_POLICY.md).

O primeiro avanço inclui métricas descritivas e a elegibilidade explícita do teste final em candles WIN. A matriz de papéis define responsáveis lógicos, reaproveita módulos existentes e aponta os insumos que faltam. [Agentes](TRADING_AGENTS.md) · [Backlog](ROADMAP.md) · [Resultados](BACKTEST_RESULTS.md).
