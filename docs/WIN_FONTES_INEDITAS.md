# Verificação de fontes para pregões inéditos do WIN

O último pregão já consultado termina em **28/11/2025**. A próxima amostra confirmatória requer ao menos 60 sessões completas, além dos blocos anteriores. O replay Renko precisa de negócios ordenados do vencimento individual. M2/M5 podem ser derivados dos mesmos negócios, depois de conferir cobertura e normalização para M1. [Especificação](MARKET_DATA_SPEC.md).

| Fonte | O que a verificação mostrou |
|---|---|
| Portara/CQG | Há contrato individual de 2026 em M1 e oferta comercial negócio a negócio. A FAQ limita as amostras públicas à avaliação de compra. [WIN M1](https://portaracqg.com/futures/int/win/) · [Negócios](https://portaracqg.com/futures/tto/win/) · [Condições de uso](https://portaracqg.com/faq/). |
| NegocIA | Há pacotes WIN M1 e tick a tick ofertados comercialmente. A amostra gratuita anteriormente conferida contém WDO de 27/11/2026. [M1](https://negociab3.com.br/ohlc/) · [Tick](https://negociab3.com.br/ticks/). |
| Profit | A Nelogica documenta teste gratuito sujeito à elegibilidade do sinal BM&F e exportação intradiária. A exportação dependerá da licença e dos limites da versão. A documentação lista oito dias de histórico por intervalo de trades no WIN. [Teste](https://ajuda.nelogica.com.br/hc/pt-br/articles/360038404452-Posso-testar-o-Profit-antes-de-contratar) · [Exportação](https://ajuda.nelogica.com.br/hc/pt-br/articles/360044287672-Como-exportar-dados-hist%C3%B3ricos-de-ativos-para-o-Excel). |
| Repositórios e arquivos públicos pesquisados | Um corpus WINFUT de junho de 2026 é citado em evidência técnica, mas o próprio repositório informa que não distribui os dados. Outro projeto lista CSVs locais sem redistribuição. O gist de WIN de 2026 tem dados diários, e o M1 publicado nele é de 2022. [go-mdc](https://github.com/marquesinteractive/go-mdc/blob/main/VALIDATION.md) · [win-wdo-quant-research](https://github.com/Tzaratin/win-wdo-quant-research#data) · [Gists](https://gist.github.com/alcindogandhi?direction=desc&sort=updated). |

A busca identificou opções comerciais e nenhum arquivo inédito, disponível e autorizado para esta rodada. O trabalho prosseguiu com testes de causalidade e um diagnóstico do histórico já consultado. [Resultados](BACKTEST_RESULTS.md).
