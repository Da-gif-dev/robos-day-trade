# Pesquisa de pullback no Renko 6R para WIN

A playlist **Curso Day Trade para Iniciantes** tinha 1.419 vídeos. A revisão priorizou quatro transcrições relacionadas ao WIN, incluindo o vídeo completo que explica o pullback Renko. [Playlist](https://www.youtube.com/playlist?list=PL4dPKG5K74yEOoJl7ZjNyFrh3XYhs66hH).

| Aula revisada | Regra identificada |
|---|---|
| [Pullback na MME 21 com Renko 6R e Keltner, nº 15](https://www.youtube.com/watch?v=yb7VUeus0ow) | O exemplo posiciona a entrada limite na MME 21, do lado da tendência dada pela MME 72. Mostra alvos próximos ao Keltner e ajuste do stop durante a operação. |
| [Pullback em médias com Renko, aula completa](https://www.youtube.com/watch?v=G5rxKbB02Uo) | MME 21/72 no fechamento e canais de Keltner. A configuração escrita admite OCO fixo de 150 pontos de alvo e 100 de stop e exige tendência longa, com confluência. [Regras escritas do curso](https://www.wallstreetinvest.com.br/estrategia-pullback-medias-renko). |
| [Retorno à média em Renko 7R, nº 42](https://www.youtube.com/watch?v=mHsxvpBYOvM) | A MME 21 é referência de saída para um retorno após afastamento. Essa estratégia está documentada para investigação posterior, com critérios de entrada ainda por especificar. |
| [Reversão com retração e projeção Fibonacci, nº 47](https://www.youtube.com/watch?v=VSVeoDNumEA) | Distingue retração de projeção e usa movimentos anteriores como âncoras. Uma automação dessa leitura exige selecionar os pivôs observáveis e registrar os níveis antes da entrada. |

## Simulação implementada

- No WIN, o tick vale cinco pontos. A regra do Renko 6R documentada pela Nelogica tem corpo de cinco ticks, continuação depois de seis ticks e inversão depois de onze ticks. O modo padrão `--renko-anchor session` começa pelo primeiro negócio de cada pregão. Para investigar a continuidade entre dias, use `--renko-anchor contract`. O modo mantém a sequência de tijolos entre pregões do mesmo vencimento e reinicia na rolagem e no início do bloco reservado. O aquecimento dos indicadores e a conciliação de posições continuam diários. O Profit documenta que um tijolo incompleto pode continuar no pregão seguinte. A equivalência de preços, horários e indicadores precisa ser conferida no gráfico. [Gráfico Renko na Nelogica](https://ajuda.nelogica.com.br/hc/pt-br/articles/360050333071-Gr%C3%A1fico-Renko) · [Continuidade do tijolo Renko](https://ajuda.nelogica.com.br/hc/pt-br/articles/54749817052059-Por-que-o-fechamento-do-gr%C3%A1fico-de-renko-%C3%A9-diferente-do-gr%C3%A1fico-de-minutos).
- Depois de 72 tijolos completos, o lado da MME 21 em relação à MME 72 precisa ficar estável por uma hora. O filtro usa o sinal da linha MACD de 12/26 e o último fechamento de tijolo. A compra limite fica na MME 21 arredondada para baixo e a venda limite, para cima. A ordem só pode preencher em um negócio posterior à sua criação, mesmo se um único negócio tiver completado vários tijolos.
- Um contrato, stop fixo de 100 pontos e alvo fixo de 150 pontos. O cenário base exige um tick além do limite para aproximar a fila, aplica um tick de slippage nas saídas a mercado e cobra R$ 0,50 por lado. O estresse exige dois ticks, acrescenta um segundo de atraso aos limites, aplica dois ticks de slippage na saída a mercado e cobra R$ 1 por lado. O cancelamento e reposicionamento da entrada usam apenas tijolos que o fluxo já fechou.
- A janela de simulação é das 09h às 17h de Brasília. A posição que restar sai pelo último negócio da janela, com slippage. Cada sessão aceita um vencimento. Preserve a sequência original mesmo em negócios com horário idêntico. O simulador checa se há observações próximas das pontas da janela e informa quantos negócios e tijolos leu. Uma amostra pode ter lacunas inteiras entre essas observações. A exposição contabiliza proporção de negócios, já que o ritmo de mercado é irregular.

```powershell
$env:PYTHONPATH = 'src'
python -m daytrade_bot.renko_research --csv data/win-negocios.csv --source 'Exportação de negócios autorizada, vencimento individual' --report reports/renko-6r.json --details
```

Com `--compare-targets`, a mesma sequência de negócios alimenta o alvo fixo de 150 pontos e a banda favorável de Keltner, com stop de 100 pontos em ambos. A banda usa MME20 e ATR20 de Wilder sobre os tijolos fechados, com multiplicador de 2,5. O alvo é arredondado à grade para dentro do canal e congelado ao abrir ou reposicionar a ordem limitada. A configuração respeita o limite de perda e desconsidera uma nova ordem se a banda deixa de cobrir seus custos. Após saídas diferentes, a disponibilidade para os próximos sinais pode diferir.

Com `--compare-expiry`, uma variante adicional conserva o OCO fixo e cancela a entrada se ela continuar pendente por cinco minutos. A expiração ocorre antes de avaliar o preenchimento do primeiro negócio naquele instante ou depois. A mesma cotação limite não rearma a entrada expirada. Um novo nível, ou um novo sinal após a invalidação, pode criar outra ordem. Os cinco minutos são um parâmetro de pesquisa. [Aulas e hipóteses](ESTUDO_PLAYLIST_WIN.md#quatro-aulas-adicionais).

Com `--compare-slow-entry`, o replay acrescenta uma variante que usa a **MME 72** dos tijolos encerrados para o preço da ordem limite. Ela compartilha a direção pelas MME 21/72, o aquecimento, o MACD, a duração da tendência e o stop e alvo fixos de 100/150 pontos da referência MME 21. Na comparação cronológica a variante entra na lista antes da seleção, quando a flag é usada. A aula combina a entrada na média com outras referências de saída. O teste mantém as saídas fixas para medir apenas a mudança da entrada. [Aula dos gatilhos Renko, 4:00–4:57](https://www.youtube.com/watch?v=d9ccrUjqSaM&t=240s).

Com `--compare-histogram`, o replay compara o sinal da linha MACD 12/26 com o sinal do histograma 26/55/9, mantendo entrada pela MME 21 e OCO fixo de 100/150 pontos. O cálculo atualiza a linha e a média do sinal a cada tijolo fechado. A aula mostra uma composição mais ampla em 5R. A adaptação testa isoladamente o sinal do histograma no 6R. Os testes com tijolos sintéticos verificaram o veto quando a linha e o histograma divergem. [MACD histograma no Renko, 8:13–10:11](https://www.youtube.com/watch?v=X6_-sQ2TLQ8&t=493s).

Com `--compare-alignment`, a variante exige ordem estrita MME 21 > MME 42 > MME 72 para compra, e inversa para venda. Usa somente tijolos fechados. Conserva MACD 12/26, preço limite pela MME 21 e OCO fixo. Os períodos e o tamanho 6R são a adaptação. A variante pode participar da seleção cronológica com a mesma flag. O teste sintético confirmou o veto de uma média intermediária fora da ordem. [Demonstração do alinhamento em 8R](https://www.youtube.com/watch?v=NxXpJF-4Y8k&t=279s).

O modo `--compare-waves` exige também a ordem estrita MME 9 > MME 21 > MME 42 > MME 66 para compra e a ordem inversa para venda. Transfere o filtro de um exemplo de WDO 3R para WIN 6R. Mantém o viés e o tempo mínimo definidos pelo par MME 21/72, o MACD 12/26, a ordem limite na MME 21 e o OCO fixo. Os testes sintéticos cobrem alinhamento, empate entre médias e execução pelo replay. A avaliação em negócios reais depende de cobertura histórica autorizada. [Exemplo em WDO 3R](https://www.youtube.com/watch?v=cQENvH0dGF4&t=73s).

O CSV usa `timestamp,symbol,price,quantity`, com fuso explícito, preço em pontos e quantidade inteira. Use os negócios individualizados e o código completo do contrato WIN. O arquivo é lido em ordem com hash dos mesmos bytes usados na análise. Cada CSV pode ter até 256 MiB. Registre origem, calendário, janela, critérios de rolagem e exclusões ao preparar o lote.

## Validação cronológica

Forneça `--holdout-start` e `--fresh-after` juntos, com datas no formato AAAA-MM-DD. A primeira data precisa estar depois do último pregão consultado no projeto e de 28/11/2025. Esse modo compara automaticamente alvo fixo, alvo Keltner e entrada com expiração. Antes de simular o bloco final, o replay registra em `*.selection.json` a candidata escolhida ou a decisão de ficar em caixa, os custos e as datas de validação. O bloco final reinicia o saldo. Os critérios finais são aplicados somente à escolha congelada.

Cada bloco precisa de pelo menos 60 sessões, com observações até 09h05 e a partir de 16h55 e sem intervalos de mais de 15 minutos entre negócios na janela. Essas checagens detectam parte das lacunas. Confira também se o calendário está completo e se a exportação traz a sequência integral de negócios. Registre um modo de âncora antes de avaliar o bloco reservado. O programa grava essa escolha no arquivo de seleção e indica em cada sessão se o construtor de tijolos veio da sessão anterior. Uma aprovação numérica encaminha a estratégia para revisão no simulador externo.

## Comparação com Profit

O Profit Web 1.0.4.77 abriu na conta **Simulador** e carregou o Replay de **WINFUT em 28/11/2025**, no bloco anterior. O relógio avançou de 08h55min00s a 08h55min03s antes da pausa. No gráfico do Replay foram aplicados e conferidos **M2, M5 e Renko 6R**. O controle de 23/12/2026 também ficou pronto. A requisição de 05/09/2025 não chegou a esse estado nas tentativas observadas. A plataforma ficou pausada e nenhuma ordem foi enviada.

A função **Estratégias de Negociação** localizada no Web mostrou OCO e ordens stop. Para compilar regras NTSL e testar uma estratégia no Replay, siga o fluxo documentado do **Editor de Estratégias** em uma versão do Profit que o disponibilize. Use a conta **Simulador**. [Editor de Estratégias](https://ajuda.nelogica.com.br/hc/pt-br/articles/9165042993691-Editor-de-Estrat%C3%A9gias-Crie-estrat%C3%A9gias-pr%C3%B3prias-atrav%C3%A9s-do-Profit) · [Teste de estratégias no Replay](https://ajuda.nelogica.com.br/hc/pt-br/articles/4403767553947-Testando-estrat%C3%A9gias-no-Replay-de-Mercado).

Use primeiro as datas do bloco anterior para comparar relógio, timestamp, OHLC fechado em 2 e 5 minutos e sequência de tijolos em 6R. Registre a configuração de sessão e do gráfico e a origem do vencimento exibido pelo WINFUT. Depois da conferência, um teste de estratégia exige a regra equivalente compilada em NTSL e operações registradas na conta Simulador. A capacidade de abrir o Replay comprova acesso à reprodução. A extração do lote e a paridade das estratégias têm verificações próprias.

Para o teste reservado, rode primeiro o validador de cada bloco de aquisição. O Renko exige as 120 datas e o vencimento correspondente com `--reserved-q1`. O programa confere a cobertura do bloco anterior antes de gravar a seleção e reiniciar o motor para 2026. O arquivo final também informa se a cobertura de 2026 foi suficiente. [Plano de aquisição](WIN_FONTES_INEDITAS.md#plano-de-aquisição-para-o-renko-6r).

```powershell
python -m daytrade_bot.renko_research --reserved-q1 `
  --holdout-start 2026-01-02 --fresh-after 2025-11-28 `
  --csv data/winv25-trades.csv --csv data/winz25-trades.csv `
  --csv data/wing26-trades.csv --csv data/winj26-trades.csv `
  --compare-slow-entry --compare-histogram --compare-alignment --compare-waves `
  --source 'Fornecedor e licença de pesquisa' --report reports/renko-q1-2026.json --details
```

1. Abra o **Replay de Mercado** no Profit e use a conta **Simulador**. Para a janela de janeiro a março de 2026, a Nelogica orienta selecionar **WINFUT** e requisitar cada data. Registre o vencimento esperado e compare a série exibida com negócios de preço sem ajuste antes de usar o Replay como evidência de paridade. [Replay de Mercado](https://ajuda.nelogica.com.br/hc/pt-br/articles/360043469772-Replay-de-Mercado) · [Consulta de contratos vencidos](https://ajuda.nelogica.com.br/hc/pt-br/articles/56851077367835-Como-acessar-contratos-vencidos-de-Mini-%C3%8Dndice-e-Mini-D%C3%B3lar-no-Replay-de-Mercado).
2. No Renko 6R, confira a origem do primeiro tijolo, os horários dos primeiros fechamentos, a primeira inversão e os valores das MME 21/72. Registre diferenças de alinhamento e aquecimento. Em seguida, confira o primeiro toque da MME 21, o negócio que qualificaria a ordem no modelo e as saídas OCO de 100/150 pontos.
3. Depois de reconciliar gráficos e preenchimentos, aplique as regras congeladas a pregões recentes fora das pesquisas anteriores. Compare separadamente custos base e estresse, volume de operações e perdas máximas. Exija lucro líquido em ambos os cenários, pelo menos 30 operações por cenário e os critérios descritos no [protocolo](RESEARCH.md) antes de cogitar uma etapa seguinte.

O modo `contract` passou pelo ensaio de 120 sessões sintéticas e preservou a seleção de ficar em caixa. O pacote BTG disponível contém candles M1. A paridade de tijolos, os preenchimentos e o desempenho dos robôs continuam sem validação nos 60 pregões reservados.
