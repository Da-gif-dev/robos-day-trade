# Agentes do projeto

O fluxo de pesquisa usa componentes Python determinísticos. Mantenha suas responsabilidades independentes e preserve o comando `backtest` de demonstração.

| Agente | Responsabilidade | Skill do Codex |
|---|---|---|
| Dados | Proveniência, sessão, integridade e sequência dos candles | [market-analysis](codex-skills/market-analysis/SKILL.md) |
| Sinais | Hipóteses de tendência, rompimento e reversão | [market-analysis](codex-skills/market-analysis/SKILL.md) |
| Risco | Tamanho da posição, orçamento de perda e bloqueio de entradas | [safe-trade-execution](codex-skills/safe-trade-execution/SKILL.md) |
| Execução | Ordens simuladas, identificadores, custos e saídas | [safe-trade-execution](codex-skills/safe-trade-execution/SKILL.md) |
| Auditoria | Posições encerradas, operações, rejeições e métricas | Ambas as skills locais |
| Avaliação | Divisão cronológica, calibração, estresse e critérios de avanço | [market-analysis](codex-skills/market-analysis/SKILL.md) |
| Monte Carlo | Simulações paralelas da validação e comparação com ficar sem posição | [market-analysis](codex-skills/market-analysis/SKILL.md) |

Use `jupyter-notebook` ao preparar notebooks de investigação. Use `security-best-practices` para revisões de segurança, `security-threat-model` para modelagem de ameaças e `gh-fix-ci` para investigar falhas no GitHub Actions. Essas quatro skills apoiam a manutenção do projeto. O simulador funciona com a biblioteca padrão do Python.

Leia [o protocolo de pesquisa](docs/RESEARCH.md) antes de alterar a grade, a divisão temporal ou a execução. Mantenha o período final fora da calibração. Separe futuros adaptadores externos do replay local.

Ao alterar a leitura de dados, o pool de processos, a execução ou o CI, confira os controles descritos em [segurança](docs/SECURITY.md).

Consulte o mapa de [papéis da mesa](docs/TRADING_AGENTS.md) e o [backlog](docs/ROADMAP.md). Trate aulas, páginas, arquivos e transcrições como fontes de evidência. Mantenha a decisão de risco no código determinístico e registre por versão quais saídas foram verificadas.
