# Verificação de fontes para pregões inéditos do WIN

O último pregão já consultado termina em **28/11/2025**. A próxima amostra confirmatória requer ao menos 60 sessões completas, além dos blocos anteriores. O replay Renko precisa de negócios ordenados do vencimento individual. M2/M5 podem ser derivados dos mesmos negócios, depois de conferir cobertura e normalização para M1. [Especificação](MARKET_DATA_SPEC.md).

| Fonte | O que a verificação mostrou |
|---|---|
| Portara/CQG | Há contrato individual de 2026 em M1 e oferta comercial negócio a negócio. A FAQ limita as amostras públicas à avaliação de compra. [WIN M1](https://portaracqg.com/futures/int/win/) · [Negócios](https://portaracqg.com/futures/tto/win/) · [Condições de uso](https://portaracqg.com/faq/). |
| NegocIA | Há pacotes WIN M1 e tick a tick ofertados comercialmente. A amostra gratuita anteriormente conferida contém WDO de 27/11/2026. [M1](https://negociab3.com.br/ohlc/) · [Tick](https://negociab3.com.br/ticks/). |
| Profit | A Nelogica documenta teste gratuito sujeito à elegibilidade do sinal BM&F e exportação intradiária. A exportação dependerá da licença e dos limites da versão. A documentação lista oito dias de histórico por intervalo de trades no WIN. [Teste](https://ajuda.nelogica.com.br/hc/pt-br/articles/360038404452-Posso-testar-o-Profit-antes-de-contratar) · [Exportação](https://ajuda.nelogica.com.br/hc/pt-br/articles/360044287672-Como-exportar-dados-hist%C3%B3ricos-de-ativos-para-o-Excel). |
| Repositórios e arquivos públicos pesquisados | Um corpus WINFUT de junho de 2026 é citado em evidência técnica, mas o próprio repositório informa que não distribui os dados. Outro projeto lista CSVs locais sem redistribuição. O gist de WIN de 2026 tem dados diários, e o M1 publicado nele é de 2022. [go-mdc](https://github.com/marquesinteractive/go-mdc/blob/main/VALIDATION.md) · [win-wdo-quant-research](https://github.com/Tzaratin/win-wdo-quant-research#data) · [Gists](https://gist.github.com/alcindogandhi?direction=desc&sort=updated). |

A busca identificou opções comerciais e nenhum arquivo inédito, disponível e autorizado para esta rodada. O trabalho prosseguiu com testes de causalidade e um diagnóstico do histórico já consultado. [Resultados](BACKTEST_RESULTS.md).

## Verificações do lote 05

| Fonte | Cobertura e acesso verificados |
|---|---|
| Trader.AI | O catálogo do conector retornou 46 símbolos. O WIN da B3 não estava disponível. |
| Nelogica | O backtest tick a tick do Profit Ultra documenta cinco dias de WIN. A DLL Real Time documenta histórico de 30 dias, em chamadas de até 10 dias. A Base Histórica comercial fornece arquivos tick a tick via sFTP e lista WINFUT desde 2012. A disponibilidade de vencimentos individuais para o recorte precisa ser confirmada. [Profit Ultra](https://ajuda.nelogica.com.br/hc/pt-br/articles/33438216858011-Backtest-Tick-a-Tick) · [DLL Real Time](https://ajuda.nelogica.com.br/hc/pt-br/articles/11166353435035-Introdu%C3%A7%C3%A3o-ao-Produto-DLL-Real-Time) · [Requisição](https://ajuda.nelogica.com.br/hc/pt-br/articles/11973319153563-Como-requisitar-trades-hist%C3%B3ricos-com-a-ProfitDLL) · [Base Histórica](https://ajuda.nelogica.com.br/hc/pt-br/articles/11169188636443-Disponibilidade-de-Dados-Hist%C3%B3ricos-para-exporta%C3%A7%C3%A3o-em-CSV). |
| MQL5 | A discussão menciona arquivos WIN/WDO M1 até junho de 2026 em oferta de troca. A publicação não entrega a amostra recente nem identifica autorização e convenção de rolagem. [Discussão](https://www.mql5.com/pt/forum/513073). |
| Backtester e Market Data Cloud | O primeiro lista futuros em séries contínuas ajustadas no plano pago. O segundo anuncia candles intradiários e arquivo tick a tick em planos comerciais. Nenhum arquivo da amostra foi obtido. [Backtester](https://backtester.com.br/blog/backtesting-mini-indice-b3) · [Market Data Cloud](https://www.marketdatacloud.com.br/precos/). |
| Boletins e arquivos da B3 | A página pública informa que seu conteúdo é de consulta informativa e veda coleta automatizada. A pesquisa usou as páginas oficiais de calendário e de vencimentos para enumerar as sessões. [Pesquisa por pregão](https://b3.com.br/pt_br/market-data-e-indices/servicos-de-dados/market-data/historico/boletins-diarios/pesquisa-por-pregao/pesquisa-por-pregao/). |

## Janela de 60 pregões para aquisição

A janela proposta começa em 02/01/2026 e termina em 31/03/2026. Ela reúne os primeiros 60 dias de pregão regular de 2026 depois de excluir fins de semana, Carnaval e a abertura especial da Quarta-feira de Cinzas. A janela de pesquisa em cada data é 09h–17h em Brasília. O contrato muda na primeira sessão regular após o vencimento de fevereiro. A escolha foi registrada antes de obter os preços. [Calendário de negociação da B3](https://www.b3.com.br/pt_br/noticias/calendario-de-negociacao-da-b3-confira-o-funcionamento-da-bolsa-em-2026.htm) · [Vencimentos](https://www.b3.com.br/main.jsp?lumA=1&lumII=8A80CB81633FBF0B016340EB990C0D5E&lumPageId=8A6882694E91F2D4014E92D6BA5C1593).

| Contrato | Datas inclusive | Sessões regulares esperadas |
|---|---|---:|
| WING26 | 02/01 a 13/02/2026 | 31 |
| WINJ26 | 19/02 a 31/03/2026 | 29 |
| Total | 02/01 a 31/03/2026 | 60 |

Cruzar as datas recebidas com o calendário antes de rodar o teste. O replay temporal exige M1 completo, sem buracos, e blocos de desenvolvimento e validação anteriores. O Renko exige negócios em ordem, um vencimento por dia e um bloco anterior de pelo menos 60 sessões completas para selecionar e congelar a hipótese. A base BTG histórica cobre os candles, e fica pendente uma base negócio a negócio para o bloco anterior do Renko. Guardar licença, arquivo, hash e mapeamento do vencimento na proveniência. A busca desta rodada confirmou as datas esperadas, com **zero sessões inéditas de preços verificadas**. [Especificação](MARKET_DATA_SPEC.md) · [Protocolo](RESEARCH.md).

## Verificações do lote 06

- A Tick Data lista negócios do mini futuro Bovespa com o identificador comercial `BM`, separado de `BR`, que é o futuro de tamanho cheio. O catálogo informa série de negócios desde junho de 2010 e a página de pedidos apresenta aquisição comercial. Para a pesquisa, confirmar explicitamente WING26 e WINJ26, data, direito de uso local e entrega com preços sem ajuste. [Cobertura](https://www.tickdata.com/historical-market-data-products/futures-data/available-futures-data/) · [Aquisição](https://www.tickdata.com/download-historical-market-data/).
- A Nelogica descreve compra por ativo, período e formato, com exportação minuto a minuto ou de negócios, via sFTP. A opção comercial é compatível com uma solicitação para o recorte especificado, sujeita à cobertura efetiva de cada vencimento. [Base Histórica](https://ajuda.nelogica.com.br/hc/pt-br/articles/11169074066715-Introdu%C3%A7%C3%A3o-ao-produto-Base-Hist%C3%B3rica-de-Dados).
- O UP2DATA é contratado por pessoas jurídicas. O catálogo descreve as informações de negócios do canal de renda variável como consolidadas do dia. Um projeto público no GitHub usa armazenamento próprio para arquivos tick a tick e não fornece o lote com licença para esta pesquisa. [UP2DATA](https://www.b3.com.br/pt_br/market-data-e-indices/servicos-de-dados/up2data/) · [Dados do canal](https://b3.com.br/pt_br/market-data-e-indices/servicos-de-dados/up2data/dados-disponiveis/) · [Repositório](https://github.com/gustavobjorgefo/b3-data-collector).

A janela segue em 02/01 a 31/03/2026. Nesta rodada, **zero dos 60 pregões foram verificados com preços autorizados**. Os testes locais de funcionamento dos replays M2/M5 e Renko 6R não medem desempenho de mercado.

## Verificações do lote 07

O boletim da B3 de 26/01/2026 permite conferir WING26 e WINJ26 e estatísticas diárias agregadas. Essa granularidade é insuficiente para executar M2, M5 ou Renko 6R. Os arquivos intradiários comerciais permanecem como fonte potencial. A nova rodada de política usou o BTG-ATS-A26 já disponível até 28/11/2025 e manteve o teste dos 60 pregões em aberto. [Boletim da B3](https://arquivos.b3.com.br/bdi/download/bdi/2026-01-26/BDI_03-4_20260126.pdf#page=55) · [Política da abertura](WIN_POLITICA_ABERTURA.md).

## Verificações do lote 08

- A Interactive Brokers lista o WIN como futuro da B3. A documentação da TWS descreve histórico de contratos vencidos e o limite de até 1.000 negócios solicitados por chamada. A cobertura efetiva dos dois vencimentos, a seleção dos negócios pelo fornecedor e a permissão de uso dependem de uma conta com acesso. Os arquivos do recorte ainda não foram obtidos. [Contrato no catálogo da IBKR](https://www.interactivebrokers.com/en/trading/margin-futures-fops.php?ex=ca&hm=us&pm=0&rgt=0&rsk=1&rst=080104010801) · [Limitações históricas](https://www.interactivebrokers.com/docs/tws-api/doc/md/market-data-limitations) · [Limite da requisição](https://ibkrcampus.com/docs/tws-api/protobuf/historical-ticks-request).
- A consulta ao Databento encontrou a B3 no catálogo de referência de instrumentos. A página de dados da Barchart e o catálogo da dxFeed nesta busca descrevem ações da B3. Essas referências não confirmam os negócios necessários de WING26 e WINJ26. [Databento](https://databento.com/security-master) · [Barchart](https://www.barchart.com/solutions/data-releases/b3-equities-delayed-data) · [dxFeed](https://dxfeed.com/market-data/equities-etfs/).

O comando `win_intake` verifica os 60 dias e gera M1 da mesma fonte de negócios usada no Renko. A execução técnica passou com 60 sessões sintéticas, 28.800 candles M1 e os replays M2, M5 e Renko 6R. O número de sessões com preços reais autorizados permanece zero. [Formato e comando](MARKET_DATA_SPEC.md#verificar-os-60-pregões-reservados).

## Verificação para o CHoCH e o Replay no Profit

| Opção | Resultado da verificação |
|---|---|
| Base Histórica Nelogica | A Nelogica consta como distribuidora licenciada para futuros na B3. A compra por período e formato inclui negócio a negócio. A cobertura efetiva por WING26 e WINJ26, preços sem ajuste, identificação dos negócios e permissão de uso no simulador local precisam constar da entrega. [Distribuidores da B3](https://www.b3.com.br/pt_br/market-data-e-indices/servicos-de-dados/market-data/distribuidores/distribuidores-licenciados/) · [Base Histórica](https://ajuda.nelogica.com.br/hc/pt-br/articles/11169074066715-Introdu%C3%A7%C3%A3o-ao-produto-Base-Hist%C3%B3rica-de-Dados). |
| Profit Replay | A sessão acessível do Profit Web mostrou o formulário de login. A Nelogica orienta a consulta de vencimentos antigos via WINFUT em cada data. O Backtest Tick a Tick no Ultra é documentado com cerca de cinco dias para o WIN. A exportação por intervalo de trades documenta oito dias, o que não confirma a opção de exportar os 60 dias antigos. [Contratos vencidos no Replay](https://ajuda.nelogica.com.br/hc/pt-br/articles/56851077367835-Como-acessar-contratos-vencidos-de-Mini-%C3%8Dndice-e-Mini-D%C3%B3lar-no-Replay-de-Mercado) · [Ultra](https://ajuda.nelogica.com.br/hc/pt-br/articles/33438216858011-Backtest-Tick-a-Tick) · [Exportação](https://ajuda.nelogica.com.br/hc/pt-br/articles/360044287672-Como-exportar-dados-hist%C3%B3ricos-de-ativos-para-o-Excel). |
| Tryd | A documentação indica repositório manual para os pregões com mais de seis meses. O destino oficial devolveu `AccessDenied` nesta consulta. O formato documentado é uma gravação para abrir no Workspace do Tryd. [Replay de Mercado](https://ajuda.tryd.com.br/hc/pt-br/articles/10255216049563-Replay-de-Mercado). |

O recorte de 02/01 a 31/03/2026 permanece pré-definido e foram confirmados **0 de 60 pregões com arquivos autorizados de negócios**. A especificação para aquisição continua sendo 31 pregões WING26 e 29 WINJ26, com cada negócio sequenciado, hora com precisão pelo menos de milissegundos quando disponível, preço em pontos sem ajuste e quantidade em contratos. A entrega deve identificar o contrato e preservar a ordem entre negócios empatados no timestamp. Para selecionar o Renko 6R, é necessário também o bloco anterior de pelo menos 60 pregões do mesmo tipo. Dados e operações detalhadas ficam locais. [Especificação de dados](MARKET_DATA_SPEC.md#verificar-os-60-pregões-reservados).

## Plano de aquisição para o Renko 6R

O bloco anterior usa os 60 pregões regulares até 28/11/2025. A rolagem foi fixada para a primeira sessão regular após o vencimento do contrato de outubro. O dia 20/11 está fora da grade pelo calendário de feriados. O bloco final preserva os 60 pregões de 2026 já reservados. A janela diária de pesquisa é 09h–17h, horário de Brasília. [Calendário B3 de 2025](https://www.b3.com.br/pt_br/noticias/calendario-de-feriados-2025.htm) · [Calendário B3 de 2026](https://www.b3.com.br/pt_br/noticias/calendario-de-negociacao-da-b3-confira-o-funcionamento-da-bolsa-em-2026.htm) · [Regra de vencimentos do WIN](https://www.b3.com.br/pt_br/produtos-e-servicos/negociacao/renda-variavel/mercado-de-acoes/futuro-de-ibovespa.htm).

| Uso | Vencimento | Datas inclusive | Pregões |
|---|---|---|---:|
| Seleção do Renko | WINV25 | 05/09 a 15/10/2025 | 29 |
| Seleção do Renko | WINZ25 | 16/10 a 28/11/2025 | 31 |
| Confirmação reservada | WING26 | 02/01 a 13/02/2026 | 31 |
| Confirmação reservada | WINJ26 | 19/02 a 31/03/2026 | 29 |

O pedido ao fornecedor deve especificar negócios executados, identificador do vencimento individual, data e hora com fuso, preço em pontos sem ajuste, quantidade em contratos e identificador ou sequência original nos empates. Deve incluir o direito de pesquisa local, a indicação de lacunas e a possibilidade de separar por pregão. Os CSVs de M1 do BTG continuam disponíveis para comparações cronológicas em candles. A configuração Renko congelada requer o bloco anterior negócio a negócio.

A busca por arquivos dos quatro vencimentos voltou a identificar ofertas comerciais da Nelogica, Portara e Tick Data. A oferta documenta a classe de dados. A disponibilidade exata por vencimento e os termos de uso dependem da entrega. Continuam **0/60** arquivos de pregão verificados em cada bloco. No ambiente acessível, o Profit Web exibiu a tela de login e o Chrome em execução não estava conectado ao controle de navegador. [Nelogica](https://ajuda.nelogica.com.br/hc/pt-br/articles/11169074066715-Introdu%C3%A7%C3%A3o-ao-produto-Base-Hist%C3%B3rica-de-Dados) · [Portara](https://portaracqg.com/futures/tto/win/) · [Tick Data](https://www.tickdata.com/historical-market-data-products/futures-data/available-futures-data/).

O ensaio técnico dos dois blocos usou 120 sessões sintéticas. Cada bloco derivou 28.800 candles M1. O replay local percorreu 12 configurações M2/M5 com dois perfis de custos e o Renko 6R conferiu formação de tijolos, 60 sessões anteriores e 60 reservadas. Essa execução confirma o encadeamento dos arquivos e o congelamento. A validação de mercado e a comparação com o Profit seguem pendentes. [Comandos](MARKET_DATA_SPEC.md#verificar-os-60-pregões-reservados) · [Replay Renko](RENKO_WIN.md).

## Rotas gratuitas verificadas

| Rota | O que está confirmado | O que falta para os 120 pregões |
|---|---|---|
| Teste do Profit | A Nelogica oferece avaliação sem custo. A liberação gratuita do sinal BM&F tem elegibilidade própria, de 15 dias uma vez a cada 12 meses. O Replay documenta `WINFUT` para datas de contratos vencidos e a automação em simulação é oferecida em licenças compatíveis. [Teste](https://ajuda.nelogica.com.br/hc/pt-br/articles/360038404452-Posso-testar-o-Profit-antes-de-contratar) · [Automação no Replay](https://ajuda.nelogica.com.br/hc/pt-br/articles/8865257831195-Como-utilizar-a-Automa%C3%A7%C3%A3o-de-Estrat%C3%A9gias). | É a primeira opção para simular no próprio Profit caso o sinal e o módulo estejam habilitados. A janela documentada de exportação de trades do WIN é de oito dias e não confirma exportação integral dos 120 pregões antigos. [Exportação](https://ajuda.nelogica.com.br/hc/pt-br/articles/360044287672-Como-exportar-dados-hist%C3%B3ricos-de-ativos-para-o-Excel). |
| MT5 autorizado da corretora | O fabricante documenta exportação dos ticks que o servidor da corretora oferece. A Genial informa que não oferece demo de MT5. A Clear anuncia demo com cobrança. [Exportação oficial MT5](https://www.metatrader5.com/pt/terminal/help/trading/market_watch) · [Genial](https://suporte.genialinvestimentos.com.br/hc/pt-br/articles/360055399332-Como-acessar-e-ativar-a-sua-conta-na-plataforma-MetaTrader-5) · [Clear](https://corretora.clear.com.br/plataformas/metatrader/). | Seria uma rota sem nova compra para quem já tem licença de uso local com os quatro vencimentos e cobertura confirmados. Nenhum acesso com esses requisitos estava disponível. O conversor local aceita exportações autorizadas e rejeita o símbolo contínuo. [Formato e comando](MARKET_DATA_SPEC.md#importar-uma-exportação-autorizada-do-mt5). |
| Tryd Pro em avaliação | O site oferece 15 dias sem cartão e divulga replay e exportação de histórico. O download exige login com corretora parceira. O manual remete ao repositório manual para gravações com mais de seis meses. [Teste Tryd](https://www.tryd.com.br/baixar) · [Replay Tryd](https://ajuda.tryd.com.br/hc/pt-br/articles/10255216049563-Replay-de-Mercado). | O endereço oficial do repositório manual não abriu na verificação anterior nem retornou os arquivos na busca atual. Cobertura de todos os pregões e exportação negócio a negócio do Replay para análise externa não confirmadas. |
| Publicações da B3 | Os boletins permitem checar calendário, vencimentos e estatísticas. O hub restringe o conteúdo a consulta informativa e veda coleta automatizada. [Hub B3](https://b3.com.br/pt_br/dados/hub-de-dados-publicos/). | Nenhum arquivo ali consultado atende à fita sequenciada e à permissão de uso exigidas pelo projeto. |

A página comercial atual da Base Histórica da Nelogica informa entrega exclusivamente em série contínua. Portanto, essa oferta por si só não comprova identificação do vencimento em cada negócio nem preços sem ajuste dos quatro contratos. A distribuição gratuita pode existir sob a política da B3, mas depende de uma oferta publicada pelo distribuidor e dos direitos concedidos ao usuário. A pesquisa permanece com **zero dos 120 pregões** em formato autorizado e verificado. [Base Histórica Nelogica](https://use.nelogica.com.br/pr-lead-lp-data-solution-aon) · [Política de Market Data da B3](https://www.b3.com.br/data/files/6D/77/9D/65/0AB929106EEC8429AC094EA8/Politica%20Comercial%20de%20Market%20Data%20v3.0.4.1.pdf#page=27).

## Replay autenticado no Profit Web

O WINFUT de 28/11/2025 foi reproduzido e pausado na conta Simulador. M2, M5 e Renko 6R foram selecionados no gráfico. A sessão está no bloco anterior. A verificação confirmou a reprodução, com **0/120 arquivos autorizados de negócios individuais** para ingestão e sem acesso ao bloco reservado de 2026 nesta rodada. [Registro da conferência](RENKO_WIN.md#comparação-com-profit).

## Busca por acesso sem custo aos dois blocos

| Fonte ou ferramenta | Cobertura constatada |
|---|---|
| B3 e `rb3` | A B3 desativou o antigo FTP. O catálogo público inclui dados consolidados de derivativos. O arquivo público com negócios individuais encontrado é de mercado à vista. [Comunicado da B3](https://www.b3.com.br/pt_br/noticias/unificacao.htm) · [Catálogo do rb3](https://cran.csail.mit.edu/web/packages/rb3/vignettes/Getting-started.html) · [Glossário da B3 para negócios à vista](https://www.b3.com.br/data/files/14/42/28/31/FEC4A8103234E0A8AC094EA8/Glossario_NegociosListados_PT.pdf#page=3). |
| BTG | O BTG-ATS-A26 fornecido ao projeto contém candles M1 e termina em novembro de 2025. O estudo do BTG-OBD-A26 descreve ações. A oferta de API da BTG Solutions lista dados históricos tick a tick em uma página comercial. [BTG-ATS-A26](https://alphalab.btgpactual.com/datasets/publication:7a74b3ae-90e0-4393-b1e0-01e61c0bedba) · [BTG-OBD-A26](https://ssrn.com/abstract=7516538) · [BTG Solutions](https://dataservices.btgpactual.com/site/pricing/business). |
| Cedro | O produto lista arquivos de negócios via FTP. A oferta consultada não publica o download autorizado e gratuito dos quatro vencimentos nas 120 datas. [Arquivo Tick By Tick](https://www.marketdatacloud.com.br/api-tick-by-tick/). |
| Profit | A exportação documenta oito dias no intervalo de trades do WIN. O instalador oficial do Profit para Windows foi obtido e teve assinatura digital válida da Nelogica. O Editor e os resultados de estratégia têm verificação própria. [Exportação](https://ajuda.nelogica.com.br/hc/pt-br/articles/360044287672-Como-exportar-dados-hist%C3%B3ricos-de-ativos-para-o-Excel) · [Download oficial](https://www.nelogica.com.br/download) · [Editor de Estratégias](https://ajuda.nelogica.com.br/hc/pt-br/articles/9165042993691-Editor-de-Estrat%C3%A9gias-Crie-estrat%C3%A9gias-pr%C3%B3prias-atrav%C3%A9s-do-Profit). |

A busca segue com **0/120 arquivos autorizados e verificados**. Os 60 pregões de janeiro a março de 2026 permanecem reservados. O diagnóstico com candles BTG tem cobertura apenas nas datas já consultadas. [Resultado local](TEMPOS_GRAFICOS_WIN.md#rompimento-de-congestão-à-tarde).
