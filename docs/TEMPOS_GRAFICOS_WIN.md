# WIN com candles de 1, 2 e 5 minutos

## Comparação dos dez agentes

Foram comparadas 30 combinações, com uma versão de cada agente da playlist em M1, M2 e M5. Cada período usou os mesmos candles M1 de origem e os mesmos pregões do mini-índice, na janela de 09h a 17h de Brasília. Um sinal só ficou disponível após o fechamento inteiro do candle agregado. Entradas, saídas, checagem de stop e alvo e atraso sob estresse continuaram na resolução de um minuto. A validade de ordens pendentes em minutos, as taxas e a derrapagem ficaram fixas por agente. O Profit também distingue cálculo com OHLC de comparação que usa os negócios em sequência. [Backtest OHLC](https://ajuda.nelogica.com.br/hc/pt-br/articles/12742147789851-Backtest-OHLC) · [Backtest Tick a Tick](https://ajuda.nelogica.com.br/hc/pt-br/articles/33438216858011-Backtest-Tick-a-Tick).

Os períodos dos indicadores continuaram em número de candles. Assim, MME 21 em M5 cobre 105 minutos nominais e em M2 cobre 42. O aquecimento também leva mais tempo em M5. A comparação mede o efeito de aplicar as regras tal como foram definidas a diferentes tempos gráficos. Uma comparação de indicadores com janelas equivalentes em minutos seria outro experimento. A literatura de microestrutura mostra que a frequência afeta certas estimativas de mercado, como a volatilidade. A vantagem de uma estratégia de negociação precisa ser medida separadamente. [Pesquisa de Aït-Sahalia, Mykland e Zhang](https://www.princeton.edu/~yacine/sampling.pdf).

### Diagnóstico em 419 sessões de 2024–2025

| Candle de sinal | Mediana do P&L dos dez agentes sob estresse | Operações sob estresse somadas entre os agentes | Agentes com pelo menos 30 operações nos dois cenários | Agentes com lucro nos dois cenários |
|---|---:|---:|---:|---:|
| M1 | −R$ 271,00 | 1.358 | 5 | 1 |
| M2 | −R$ 119,50 | 871 | 5 | 1 |
| M5 | −R$ 71,00 | 617 | 3 | 2 |

As operações somadas são de simulações independentes. Um mesmo pregão ou movimento pode aparecer em vários agentes. Em relação a M1, oito agentes tiveram P&L maior em M2 e sete em M5 sob estresse. Parte da melhora veio de reduzir ou eliminar operações. O cruzamento com MACD, HiLo, VWAP e volume em M2 teve +R$ 167 em 20 operações sob estresse. O martelo confirmado em M5 teve +R$ 269 em sete operações. Ambos ficaram abaixo das 30 operações exigidas em cada cenário.

A seleção usou 574 pregões de 2020–2022 e 230 de 2023. Na validação, nenhuma das 30 combinações superou o critério de seleção com 4.096 reamostragens, e caixa foi a escolha congelada. Os 419 pregões finais já foram consultados em outras rodadas. A tabela é diagnóstico histórico. [Dados BTG-ATS-A26](https://alphalab.btgpactual.com/datasets/publication:7a74b3ae-90e0-4393-b1e0-01e61c0bedba).

## Dois setups estudados de outras aulas

| Setup | Regra programada | Operações e P&L base | Operações e P&L sob estresse |
|---|---|---:|---:|
| Pullback em M2 da Atom | MMS 9 e Hull 50 alinhadas, correção na MMS e candle de força na retomada. Rompimento dispara entrada, stop um tick além do extremo oposto e alvo de 1R. Para automatizar a correção, o candle anterior precisa tocar o valor da MMS que já estava disponível na abertura dele. [Aula da Atom, 4:30–7:50 e 14:52–14:59](https://www.youtube.com/watch?v=Nb-j-ll_hZg&t=270s) · [Fórmula da Hull](https://alanhull.com/the-hull-moving-average/). | 1.307 · −R$ 5.658 | 543 · −R$ 4.107 |
| Rompimento de pivô em M5 do Masuda | MME 9 e 21 e histograma MACD 55/26/9. Após cruzar a MME 9, identifica o pico com uma barra seguinte completa e arma o rompimento a favor da direção. Para a formalização, o cruzamento precisa ter ocorrido há 2 a 8 candles, a correção permanece do lado favorável da MME 9, o stop fica atrás da correção e o alvo é de 1,5R. A regra espelha compra e venda. [Aula do Masuda, 16:13–19:31](https://www.youtube.com/watch?v=yPNZS3OeQlU&t=973s). | 160 · −R$ 1.725 | 155 · −R$ 2.345 |

No programa, 1R é a distância entre a entrada simulada e o stop em pontos, antes dos custos. As duas regras foram congeladas antes da execução e mantiveram caixa em sua própria validação cronológica. As hipóteses de formalização, como a definição de candle de força e o prazo de validade de dois candles para o gatilho, estão no código e precisam ser lembradas ao comparar os exemplos no Profit.

A aula do Stormer exemplifica marcar a faixa do pregão anterior, observar a reação a ela e calcular o risco até a mínima. Serve como referência para estudar onde ocorrem rompimentos e falhas de rompimento. Usar a máxima ou mínima do dia anterior como filtro em outro teste exige dados da sessão inteira e controle de vencimento. [Aula do Stormer, 22:42–25:16](https://www.youtube.com/watch?v=9ZXEr5b2q8I&t=1362s).

## Filtros experimentais em M2 e M5

O pullback M2 mantém as entradas e saídas da Atom e pede confirmação no último M5 já fechado. São necessários 22 candles M5. Para compra, a MME 9 de M5 deve subir e ficar acima da MME 21. Para venda, a condição se inverte. O pivô M5 mantém o sinal de Masuda e exige que o volume da barra de confirmação ultrapasse a média aritmética dos 21 candles anteriores. O cálculo lê a coluna `volume` do CSV na unidade fornecida. A aula inspira as duas hipóteses com uma combinação diferente de tempos e volume financeiro. [Aula sobre confirmação e volume](https://www.youtube.com/watch?v=14shqWFPKi0&t=120s).

As duas versões de referência e as duas versões filtradas foram comparadas em 1.223 sessões do BTG-ATS-A26. A seleção usou desenvolvimento em 2020–2022 e validação em 2023. A rodada manteve caixa. Estes resultados dos 419 pregões de 02/01/2024 a 28/11/2025 são diagnósticos, com datas já consultadas. Valores líquidos para um contrato em simulações independentes. [Dados BTG-ATS-A26](https://alphalab.btgpactual.com/datasets/publication:7a74b3ae-90e0-4393-b1e0-01e61c0bedba).

| Versão | Operações e P&L base | Operações e P&L sob estresse |
|---|---:|---:|
| Pullback M2 de referência | 1.307 · −R$ 5.658 | 543 · −R$ 4.107 |
| Pullback M2 com contexto M5 | 644 · −R$ 3.286 | 256 · −R$ 2.549 |
| Pivô M5 de referência | 160 · −R$ 1.725 | 155 · −R$ 2.345 |
| Pivô M5 com filtro de volume | 39 · −R$ 432 | 38 · −R$ 662 |

Os filtros reduziram o total de operações e as perdas acumuladas. Nenhuma das quatro versões ficou positiva nos cenários testados. A próxima confirmação depende de pregões inéditos.

## Reproduzir

```powershell
$env:PYTHONPATH = 'src'
$dados = @('--csv', 'data/win-2022.csv', '--csv', 'data/win-2023.csv', '--csv', 'data/win-2024.csv',
           '--source', 'Exportação autorizada de WIN', '--price-basis', 'Contratos sem ajuste e rolagem documentada',
           '--validation-start', '2023-01-01', '--holdout-start', '2024-01-01')
python -m daytrade_bot.win_research @dados --rules playlist --compare-timeframes --report reports/comparacao-m1-m2-m5.json
python -m daytrade_bot.win_research @dados --rules aulas-m2-m5 --report reports/aulas-m2-m5.json
```

Use datas inéditas para confirmação e um nome novo para cada relatório. A comparação dos tempos inclui um critério adicional de sensibilidade para a candidata selecionada. Pelo menos um tempo gráfico vizinho da mesma estratégia precisa manter lucro e amostra mínima nos dois perfis do bloco final. O relatório guarda o arquivo de seleção antes de executar esse bloco. [Protocolo de pesquisa](RESEARCH.md).

Para as versões filtradas, use `--rules aulas-filtradas`. Para uma rodada confirmatória, informe `--fresh-after` com a data do último pregão já consultado. A data de `--holdout-start` precisa ser posterior a ela e a 28/11/2025. Use pelo menos 60 sessões completas em cada bloco cronológico. Sem declarar o corte, a comparação fica em `research_only`.

## Inside bar M2 e 1-2-3 M5

O modo `--rules aulas-formacoes` compara duas novas regras com o pullback M2 e o pivô M5 de referência. O inside bar exige que máxima e mínima do segundo candle estejam estritamente dentro da barra anterior. A MME 21 precisa ter inclinação no sentido da operação nos três últimos intervalos e o fechamento precisa estar do lado correspondente. A entrada é um tick além do candle interno, e o stop fica um tick além do extremo oposto da barra-mãe. [Inside bar, 6:06–7:15](https://www.youtube.com/watch?v=_bCb6mODsmM&t=366s).

O 1-2-3 busca um extremo estrito no segundo dos três candles e confirma ao fechar o terceiro. A entrada supera o extremo do terceiro por um tick e o stop fica um tick além do pivô no segundo. O fechamento três candles antes do primeiro precisa indicar movimento prévio contrário à reversão. O filtro de tendência, as tolerâncias de um tick e o alvo de 1,5R são escolhas do projeto para tornar as regras comparáveis. Os gatilhos obedecem à validade e aos custos do replay. [Setup 1-2-3, 10:08–11:08 e 14:20–14:56](https://www.youtube.com/watch?v=r2Uj37a4tQI&t=608s).

O diagnóstico usou as mesmas 1.223 sessões do BTG-ATS-A26. Caixa foi a escolha na validação de 2023. Nos 419 pregões já consultados de 2024–2025, um contrato simulado produziu os resultados abaixo. O modo exige `--fresh-after` para poder avançar em uma rodada confirmatória. [Dados BTG-ATS-A26](https://alphalab.btgpactual.com/datasets/publication:7a74b3ae-90e0-4393-b1e0-01e61c0bedba).

| Hipótese | Operações e P&L base | Operações e P&L sob estresse |
|---|---:|---:|
| Inside bar M2 | 1.671 · −R$ 6.081 | 1.660 · −R$ 10.923 |
| Reversão 1-2-3 M5 | 1.565 · −R$ 2.620 | 1.530 · −R$ 7.133 |

## Harami M2 e estrela M5

O modo `--rules aulas-reversao` compara as duas novas hipóteses com o pullback M2 e o pivô M5 de referência. A vela intermediária tem corpo de até metade da primeira e a terceira fecha além do meio do corpo da primeira na direção da reversão. O harami exige corpo intermediário dentro do primeiro. A estrela exige pausa no lado do movimento anterior em relação ao ponto médio. A entrada e o stop ficam um tick além dos respectivos extremos da confirmação, com alvo de 1,5R. Os tempos, limiares, espelhamento e alvo são escolhas do projeto. [Harami confirmado, 2:43–4:00](https://www.youtube.com/watch?v=KflOWgp-HI4&t=163s) · [Estrela da manhã, 0:18–1:30](https://www.youtube.com/watch?v=2AABOk_y19A&t=18s).

O BTG-ATS-A26 forneceu 574 sessões de desenvolvimento, 230 de validação e 419 de diagnóstico em datas já analisadas. Caixa foi a escolha cronológica. O drawdown usa as marcações do replay M1 e a exposição representa a fração das barras com posição. [Dados BTG-ATS-A26](https://alphalab.btgpactual.com/datasets/publication:7a74b3ae-90e0-4393-b1e0-01e61c0bedba).

| Hipótese | Custos | Operações | P&L líquido | Drawdown | Fator de lucro | Acerto | Payoff | Exposição |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Harami M2 | Base | 240 | −R$ 101 | 2,36% | 0,97 | 40,00% | 1,46 | 1,86% |
| Harami M2 | Estresse | 201 | −R$ 437 | 3,19% | 0,88 | 40,30% | 1,30 | 1,94% |
| Estrela M5 | Base | 492 | −R$ 1.753 | 9,82% | 0,86 | 41,46% | 1,21 | 9,77% |
| Estrela M5 | Estresse | 446 | −R$ 1.940 | 9,39% | 0,84 | 40,58% | 1,23 | 10,20% |

## Rompimento da faixa de abertura

O modo `--rules abertura` compara a hipótese em M2 e M5 com o pullback M2 e o pivô M5 de referência. Cada sessão fixa a máxima e a mínima dos primeiros 30 minutos. A primeira barra posterior que fecha fora da faixa até 11h arma o gatilho um tick além de seu extremo. Um pavio sem fechamento fora da faixa deixa o sinal aberto à primeira confirmação posterior. O stop fica um tick dentro do nível rompido e o alvo é 1,5R. É avaliada uma tentativa por sessão. Horário, faixa e níveis são a formalização do projeto. [Estudo da abertura, posições 91, 97 e 99](REVISAO_PLAYLIST_WIN_LOTE_04.md).

A execução conserva os perfis de custo M1, o atraso sob estresse e a validade de dois candles do gatilho. O limite das 11h refere-se ao fechamento de confirmação. Uma ordem já armada segue a validade simulada. [Resultados da rodada](BACKTEST_RESULTS.md#rompimento-da-abertura-em-m2-e-m5).

## Retorno ao centro do Keltner

O modo `--rules keltner` compara a regra em M2 e M5 com as referências Atom M2 e Masuda M5. A aula recomenda M5 ou períodos maiores. O caso de compra exige MME 20 acima da MME 60 e fechamento abaixo do canal de Keltner, com alvo na MME 20. A adaptação testa também M2 e o espelhamento na venda. Usa bandas a 2 ATR de 20 períodos com suavização de Wilder e no mínimo 60 barras fechadas da sessão. O stop fica um tick além do extremo adverso do candle de sinal. [Parâmetros na aula](https://www.youtube.com/watch?v=hzNDg1-f0To&t=229s) · [Exemplo de compra e alvo](https://www.youtube.com/watch?v=hzNDg1-f0To&t=477s).

O alvo é fixado na MME 20 do sinal. A entrada é simulada na abertura elegível após o fechamento, com atraso no estresse e veto por salto de preço ou relação líquida de risco e retorno abaixo do mínimo. [Resultados](BACKTEST_RESULTS.md#retorno-ao-centro-do-keltner).

## Rompimento de congestão à tarde

O material da L&S descreve uma operação de rompimento de congestão à tarde, a favor de uma tendência intradiária bem estabelecida no gráfico de 15 minutos. A versão do projeto usa M2 e M5, com as mesmas janelas em minutos, e compara os resultados com as regras de referência Atom M2 e Masuda M5. [Método Leandro DT, terceiro setup](https://media.leandrostormer.com.br/ls/mkt/campanha-analise-ebook/metodos-para-operar-mercado-ebook-LS-Analise.pdf#page=12).

- O sinal usa 60 minutos de contexto, 20 minutos de congestão e um candle fechado de confirmação, nessa ordem. O movimento do contexto precisa cobrir pelo menos metade da sua amplitude. A amplitude da congestão pode ter até metade da amplitude do contexto.
- A confirmação fecha pelo menos um tick fora da congestão, na direção do movimento, das 13h às 16h de Brasília. A entrada é armada um tick além da confirmação, o stop fica um tick além da borda oposta da congestão e o alvo é de 1,5R. O replay executa em M1 com a validade de dois candles do gráfico de sinal e os perfis de custo existentes.

O diagnóstico do BTG-ATS-A26 usou 574 sessões de 2020–2022 para desenvolvimento, 230 de 2023 para seleção e 419 sessões de 2024–2025 já consultadas para medir as regras congeladas. As 4.096 reamostragens mantiveram **caixa**. Os números abaixo são desse diagnóstico, para um contrato, e o bloco de 2026 permaneceu reservado. [Dados BTG-ATS-A26](https://alphalab.btgpactual.com/datasets/publication:7a74b3ae-90e0-4393-b1e0-01e61c0bedba).

| Gráfico | Custos | Operações | Resultado líquido | Drawdown | Fator de lucro | Acerto | Payoff | Exposição |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| M2 | Base | 258 | −R$ 1.617 | 7,53% | 0,78 | 39,53% | 1,18 | 9,05% |
| M2 | Estresse | 238 | −R$ 2.230 | 9,98% | 0,69 | 38,24% | 1,11 | 9,13% |
| M5 | Base | 206 | −R$ 927 | 5,71% | 0,83 | 39,81% | 1,23 | 8,31% |
| M5 | Estresse | 196 | −R$ 1.864 | 7,91% | 0,69 | 35,20% | 1,26 | 8,34% |

Para reproduzir o diagnóstico com M1 autorizado, rode `win_research` com `--rules congestao-tarde`, `--validation-start 2023-01-01` e `--holdout-start 2024-01-01`. A definição das janelas e os dois perfis ficam no arquivo de seleção.
