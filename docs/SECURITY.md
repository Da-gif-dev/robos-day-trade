# Segurança do laboratório

A revisão cobre a CLI Python local, arquivos de mercado, agentes, processos de simulação e GitHub Actions. O fluxo supõe um operador com acesso à máquina. Um fornecedor de CSV pode controlar o conteúdo recebido. O replay roda em memória e sua corretora é simulada. Futuras contas demo externas, credenciais de corretora e serviços compartilhados exigem revisão própria.

| Prioridade | Risco observado | Controle aplicado e limite |
|---|---|---|
| Alta para a integridade da análise | Um CSV malformado ou modificado entre leitura e cálculo do hash poderia distorcer a validação ou a procedência. | O carregador valida esquema, linhas, números finitos e tamanho. A análise e o SHA-256 usam o mesmo snapshot. O hash identifica o conteúdo lido, enquanto autenticidade e licenciamento dependem da fonte. [Carregador](../src/daytrade_bot/market_data.py#L22) |
| Média para a disponibilidade local | Arquivos volumosos ou lotes muito grandes podem esgotar memória e CPU. | Há tetos de 32 MiB, 250.000 candles, 20.000 cenários e oito processos, além de um orçamento que considera candidatas e sessões. O pool recebe somente vetores numéricos preparados pelo avaliador e executa funções do projeto. Os processos usam as permissões da conta local. [Agente Monte Carlo](../src/daytrade_bot/monte_carlo.py#L89) |
| Alta para a integridade da execução simulada | Um erro na coordenação poderia publicar um resultado com ordens duplicadas, saldo negativo, venda descoberta ou caixa inconsistente. | A execução checa saldo, stop, posição e identidade da ordem. O replay rejeita sessões repetidas e reconcilia caixa e operações ao encerrar cada sessão. As chaves de deduplicação valem dentro do processo. [Execução](../src/daytrade_bot/agents.py#L151) e [replay](../src/daytrade_bot/replay.py#L112) |
| Média para a cadeia de suprimentos | Uma tag móvel de uma ação ou uma instalação desnecessária pode introduzir código no runner. | O CI usa revisões oficiais fixadas por SHA, token somente leitura e checkout sem persistência da credencial. Os testes carregam o código de `src` com biblioteca padrão, sem instalação de pacotes. [Workflow](../.github/workflows/ci.yml) e [orientação do GitHub](https://docs.github.com/en/actions/reference/security/secure-use) |
| Média para a confidencialidade | Relatórios, dados e chaves armazenados junto ao projeto podem entrar no histórico Git. | Regras de exclusão cobrem dados, relatórios, ambientes e extensões comuns de chave. Revise arquivos adicionados antes do commit. A exclusão não remove conteúdo já rastreado nem substitui um cofre. [Regras Git](../.gitignore) |

O relatório de pesquisa é criado exclusivamente em um caminho indicado pelo operador e recusa sobrescrever um arquivo existente. Scripts de terceiros, alterações no Python local e provedores de CI têm seu próprio modelo de confiança. Antes de conectar uma corretora, reavalie principalmente isolamento de segredos, permissões da API, perda de conexão, reconciliação persistente e autenticação de dados.

## Fronteira de pesquisa e execução

Os títulos, páginas, anexos e transcrições entram como conteúdo para análise. As rotinas de catálogo e revisão validam schema, usam parâmetros no SQLite e armazenam notas como dados. Uma afirmação de aula exige evidência, decisão de pesquisa e revisão Git antes de virar regra. O conteúdo externo não tem uma rota para os parâmetros do corretor ou para o motor de risco. [Fila](../src/daytrade_bot/playlist_review.py) · [Arquitetura](ARCHITECTURE.md).

| Ameaça | Impacto | Controle e limite |
|---|---|---|
| Fonte altera metadados, notas ou esquema | Integridade da pesquisa | Vincular posição, ID, fonte e timestamp. Revisar alterações do catálogo e deixar mídia e SQLite nas pastas locais ignoradas. |
| CSV repetido, adulterado ou cronologicamente contaminado | Material | Hash, intervalos, protocolo de congelamento e marcador de elegibilidade. A licença e a data de disponibilidade ainda dependem da origem. |
| Ativação por conteúdo ou credencial | Alto se houver integração futura | Dependência exclusiva do `PaperBroker`, sem cliente de ordens reais no projeto. O veto deve continuar fora do LLM. |
| Duplicação de ordem após reinício ou estado divergente | Alto em paper conectado | Idempotência em memória já existe em componentes locais. Persistência, reconciliação e condições de retomada aguardam adaptação externa. |

No ambiente de CI, as ações ficam fixadas por SHA e o token tem permissão de leitura. A política do futuro dashboard precisará de caminho de leitura, revisão de entrada e logs com acesso próprio. [Protocolo de paper](PAPER_TRADING_PROTOCOL.md).

A triagem de legendas lê arquivos locais de até 2 MiB, confere o ID quando a origem o declara e rejeita marcações fora de ordem. Sua saída descreve trechos sugeridos e não altera o catálogo, o SQLite nem os parâmetros de simulação. As legendas e a saída com falas ficam em pastas locais excluídas do Git. [Fluxo de triagem](GUIA_REVISAO_PLAYLIST_WIN.md#triagem-em-lote).

O seletor WIN toma uma decisão simulada por sessão entre chaves de estratégia do projeto e caixa. O replay mantém a gestão de risco e a conciliação existentes. A política aprende apenas no bloco de desenvolvimento, passa pelos critérios da validação e grava sua seleção em arquivo exclusivo antes de preparar o bloco final. [Política de pesquisa](WIN_POLITICA_ABERTURA.md).

A normalização dos 60 pregões reutiliza o leitor de negócios do Renko, verifica a data e o vencimento de cada negócio dentro da janela e rejeita dias sem cobertura. O CSV derivado usa um caminho novo e aparece somente após a validação. A política de janelas móveis separa a decisão das recompensas do próprio pregão. [Dados](MARKET_DATA_SPEC.md#verificar-os-60-pregões-reservados) · [Política](WIN_POLITICA_ABERTURA.md#janelas-móveis-de-120-e-240-pregões).

O QuantDesk aceita apenas o modo de backtest local e usa a biblioteca padrão. O TOML tem limite de tamanho e esquema de risco explícito. Os testes conferem o bloqueio dos ambientes externos, o kill switch e o veto entre semanas. O painel recebe apenas um relatório de tamanho limitado, escapa o JSON incorporado e insere dados com `textContent`. A política do HTML autoriza apenas os hashes do CSS e JavaScript do projeto. O painel não possui rede, envio de formulários, entrada de credenciais ou API de ordens. [Veto](../src/daytrade_bot/win_risk.py) · [Painel](../src/daytrade_bot/desk_dashboard.py) · [Testes](../tests/test_quantdesk.py).
