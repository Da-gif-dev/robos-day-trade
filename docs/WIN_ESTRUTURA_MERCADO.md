# Agentes de estrutura do WIN

O pacote `estrutura` avalia oito agentes de sinal, quatro regras em M2 e as mesmas quatro em M5. As definições do código são próprias, a partir dos métodos públicos do LuxAlgo e dos trechos já revisados da Wall Street Invest. O avaliador roda os agentes individualmente, com os controles Atom M2, pivô Masuda M5 e caixa, usando o mesmo replay em M1. [Price Action Concepts](https://www.luxalgo.com/library/indicator/luxalgo-price-action-concepts/) · [Código dos agentes](../src/daytrade_bot/strategies/win_structure.py).

## Regras do primeiro experimento

| Família | Regra do laboratório | Evidência |
|---|---|---|
| `bos_reteste` | Depois que o primeiro rompimento estabelece a direção, um novo fechamento pelo menos um tick além de outro pivô, no mesmo sentido, arma um reteste. Pela janela dos cinco candles seguintes, o primeiro toque com fechamento do lado do rompimento gera sinal. Fechamento no nível ou do lado oposto invalida a espera. | [BOS e CHoCH](https://www.luxalgo.com/library/indicator/Market-Structure-CHoCH-BOS-Fractal-LuxAlgo/) · [WSI 197, reteste do pivô](https://www.youtube.com/watch?v=q8oI6L_qB0o&t=857s). |
| `varredura_pivo` | O extremo supera um pivô confirmado em pelo menos um tick e o fechamento volta para dentro. Exige rejeição inequívoca de um lado e arma uma reversão. Cada pivô só pode registrar uma varredura. Candles registram o movimento e a rejeição do preço. | [Varredura de liquidez](https://www.luxalgo.com/library/concept/liquidity-sweep/) · [WSI 202, aparente continuação e reversão](https://www.youtube.com/watch?v=Ztjsi2sS3Ig&t=270s). |
| `choch_varredura` | Após a varredura, exige em um candle posterior, até a sexta barra, fechamento além do pivô oposto em direção contrária à estrutura vigente. Revisitar o extremo da varredura invalida a hipótese. | [Estrutura e possível reversão](https://www.luxalgo.com/library/indicator/luxalgo-price-action-concepts/). |
| `fvg_reteste` | A primeira e a terceira barra deixam uma separação de no mínimo um tick entre seus extremos. A barra do meio se move no sentido do gap e tem corpo de pelo menos 60% da amplitude. Guarda a zona mais recente por direção. No primeiro toque, até a oitava barra seguinte, exige fechamento para fora a favor do movimento sem tocar a borda distante. | [Fair Value Gap e padrões de candles](https://www.luxalgo.com/blog/how-to-trade-gaps-with-candlestick-patterns/). |

Um pivô é um extremo estrito em relação a dois candles de cada lado. Pode ser usado a partir da próxima barra depois da confirmação pelo segundo candle da direita. O estado reinicia por pregão. A entrada exige um tick além do extremo favorável do candle que gerou o sinal. O stop fica um tick além do extremo adverso desse candle, do extremo da varredura no CHoCH ou da borda distante no FVG. O alvo nominal é 1,5 vez a distância entre preço executado e stop. Um tick do WIN são cinco pontos, equivalentes a R$ 1 por contrato. [Especificação do WIN na B3](https://www.b3.com.br/lumis/portal/file/fileDownload.jsp?fileId=8A828D2951C9C377015221CF257F5253#page=1).

Os agentes de dados, risco, execução e auditoria do replay são compartilhados. O cenário base cobra um tick de deslizamento e R$ 0,50 de taxa por lado. O estresse cobra dois ticks e R$ 1 por lado, com um minuto adicional antes de liberar a entrada. O cancelamento por stop anterior à entrada, os limites de ordem e de sessão e os relatórios cronológicos são os do protocolo existente. O motor seleciona antes de preparar o bloco final. [Pesquisa](RESEARCH.md) · [Segurança](SECURITY.md).

## Diagnóstico com candles históricos

Foram usados 1.223 pregões do BTG-ATS-A26 após verificar cobertura e vencimento. São 574 de desenvolvimento entre 2020 e 2022, 230 de seleção em 2023 e 419 já consultados de 02/01/2024 a 28/11/2025. A seleção por 4.096 cenários, com semente 991, escolheu **caixa**. As oito regras e os dois controles ficaram negativos em 2023 sob estresse. [Fonte BTG](https://alphalab.btgpactual.com/datasets/publication:7a74b3ae-90e0-4393-b1e0-01e61c0bedba).

| Agente | 2023 estresse | 2024–25 base | 2024–25 estresse | Operações sob estresse em 2024–25 |
|---|---:|---:|---:|---:|
| BOS reteste M2 | −R$ 1.915 | −R$ 2.001 | −R$ 4.152 | 702 |
| Varredura de pivô M2 | −R$ 5.264 | −R$ 5.991 | −R$ 9.722 | 1.486 |
| CHoCH pós-varredura M2 | −R$ 1.687 | +R$ 1.089 | +R$ 477 | 172 |
| FVG reteste M2 | −R$ 5.851 | −R$ 3.644 | −R$ 9.505 | 1.311 |
| BOS reteste M5 | −R$ 1.000 | −R$ 354 | −R$ 1.234 | 256 |
| Varredura de pivô M5 | −R$ 4.829 | −R$ 3.163 | −R$ 5.127 | 801 |
| CHoCH pós-varredura M5 | −R$ 105 | −R$ 138 | −R$ 417 | 60 |
| FVG reteste M5 | −R$ 2.073 | −R$ 595 | −R$ 1.330 | 561 |
| Atom pullback M2 | −R$ 2.030 | −R$ 5.658 | −R$ 4.107 | 543 |
| Pivô Masuda M5 | −R$ 732 | −R$ 1.725 | −R$ 2.345 | 155 |

O CHoCH pós-varredura M2 ficou positivo no diagnóstico reutilizado, com fator de lucro 1,11 sob estresse. Seu drawdown de 3,86% excedeu o teto do protocolo de 3%. O intervalo empírico de 95% para o P&L médio diário incluiu zero, de −R$ 3,20 a +R$ 5,65. A retirada dos três melhores pregões deixou −R$ 133 e o bloco de desenvolvimento ficou em −R$ 3.490 sob estresse. O resultado registrado foi `research_only`, com `holdout_eligibility=previously_seen`.

Para reproduzir com seus arquivos M1, use a CLI existente com as datas abaixo. Para uma avaliação posterior, declare a última data consultada com `--fresh-after`, reserve ao menos 60 pregões completos posteriores a ela e conserve o arquivo de seleção gerado pela CLI.

```powershell
$env:PYTHONPATH = 'src'
python -m daytrade_bot.win_research --rules estrutura --csv caminho/win-m1.csv `
  --source historico-autorizado --price-basis contrato-individual-sem-ajuste `
  --validation-start 2023-01-01 --holdout-start 2024-01-01 `
  --report reports/wsi-win-estrutura-diagnostico.json
```

O arquivo BTG lido localmente tem SHA-256 `dc9a661df39efa85de1032d71cc2a8cca1a4a8626ac8698bb974a829337a4e23`. Os relatórios locais com a proveniência BTG e as operações detalhadas estão em `reports/`. O SHA-256 do diagnóstico é `5fef451aca5ccd7df2978f3f0ecbc2b37f566d5559e0aabea955e65dd10edf51`. O da seleção anterior ao diagnóstico é `2613251ba1cb844c59713079d01abd129d5426e7b67e70e8109b2173365e7e25`. A execução por candles é local.

## Caminho para mais evidência

1. Medir a contribuição de um filtro por vez. A confirmação em M5 fechado antes do gatilho M2 e o volume relativo a candles anteriores são hipóteses separadas. Comparar cada uma com a regra sem filtro e caixa em desenvolvimento e validação. As médias e o MACD do projeto já oferecem referências para tendência e momento. As camadas do LuxAlgo são inspiração para esses testes. [WSI 125, pivô com MME9](https://www.youtube.com/watch?v=tH0l8KtKOP0&t=47s) · [WSI 275, volume relativo](https://www.youtube.com/watch?v=XkAj506249c&t=400s) · [Signals & Overlays](https://www.luxalgo.com/library/indicator/luxalgo-signals-overlays/) · [Oscillator Matrix](https://www.luxalgo.com/library/indicator/luxalgo-oscillator-matrix/).
2. Reservar negócios sequenciados e autorizados do WIN em pregões inéditos. São necessários para reproduzir o Renko 6R, confirmar a ordem intraminuto e testar se a estrutura M2/M5 acrescenta informação ao gatilho de um tijolo concluído. Medidas de volume por preço requerem os negócios. Hipóteses sobre ordens passivas, fila e cancelamentos requerem eventos do livro, com lado agressor verificável quando pertinente. [WSI 221, configuração 6R](https://www.youtube.com/watch?v=9u-WlPUD-Qc&t=251s) · [Renko no laboratório](RENKO_WIN.md) · [Fontes pesquisadas](WIN_FONTES_INEDITAS.md).
