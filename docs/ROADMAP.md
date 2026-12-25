# Roadmap priorizado

| Prioridade | Entrega | Critério verificável |
|---|---|---|
| P0 · Auditoria | Checkpoint, mapa de componentes, dados e riscos | Commit identificável, suíte local e lacunas publicadas. [Auditoria](PROJECT_AUDIT.md). |
| P0 · Research Intelligence | Recuperar as posições 254, 263 e 264. Seguir os próximos itens a partir de 277 | Cobertura integral por método no registro. Cada lacuna de acesso tem posição e estado. [Fila](GUIA_REVISAO_PLAYLIST_WIN.md). |
| P0 · Market Data | Conseguir base autorizada e inédita de WIN M1 e negócio a negócio | Hash, contrato, dias completos, calendário, origem, rolagem e data de corte comprováveis. [Especificação](MARKET_DATA_SPEC.md) · [Fontes consultadas](WIN_FONTES_INEDITAS.md). |
| P1 · Strategy Lab | Abertura M2/M5 implementada e diagnosticada. Pré-registrar falso rompimento e hipóteses VWAP | Uma hipótese por versão, testes de causalidade e comparação com caixa. [Catálogo](STRATEGY_CATALOG.md). |
| P1 · Validação | Executar período inédito, sensibilidade e auditoria de seleção | A versão fica congelada antes do teste final. Guardar todas as candidatas e custos. |
| P1 · Risk and Execution | Unificar desenho de veto independente para paper e realizar testes de falha | Perda diária/semanal, drawdown, ordens, kill switch, rejeições, preenchimentos parciais e reconciliação rastreados. |
| P2 · Multiagent Intelligence | Definir contrato de sinal, governança de conflitos e regime probabilístico | Dado disponível no tempo, probabilidades calibradas e comparação com critérios simples. |
| P2 · Dashboard | Painel local histórico e sintético do QuantDesk disponível. Telemetria da fila e paper externo aguardam integração. | Rotular histórico, replay e paper separadamente, com origem, versão e timestamps. [Painel](QUANTDESK.md). |
| P3 · Paper Trading e auditoria | Reconciliação com Profit ou adaptador paper autorizado e revisão independente | Reproduzir ordens em cenários distintos, verificar divergências e invariantes e documentar suspensões. |

ML depende de dados com tempos de disponibilidade e validação causal. A primeira comparação deve usar um modelo simples, como regressão logística calibrada, antes de árvores, boosting ou modelos probabilísticos de regime. Uma decisão sobre persistência de ordens e arquitetura de streaming precisa de volume, licença e escopo de paper estabelecidos.
