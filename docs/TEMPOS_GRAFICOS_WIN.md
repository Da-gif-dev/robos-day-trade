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
