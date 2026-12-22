# Política mínima de risco

Antes de qualquer integração real, registre valores explícitos para:

- perda máxima diária e semanal;
- exposição e quantidade máximas por ativo;
- número máximo de ordens, posições e tentativas de reconexão;
- slippage máximo, faixa de preço e validade da cotação;
- horários permitidos e bloqueio antes/depois de leilões;
- stop obrigatório no servidor da corretora, quando suportado;
- botão de emergência que cancele ordens e impeça novas entradas;
- reconciliação periódica entre estado local e corretora;
- alertas independentes e logs imutáveis.

## Critérios para revisão em paper externo

1. Backtest com dados fora da amostra, custos e slippage realistas.
2. Walk-forward sem ajuste nos dados usados para avaliação.
3. Paper trading por período representativo, incluindo desconexões e rejeições.
4. Testes de duplicidade, clock, perda de dados e reinício do processo.
5. Reconciliação independente, critérios de suspensão e reprodução do estado após falha.

Os limites locais de operação, exposição de um contrato e perda diária são aplicados pelos simuladores WIN. O limite semanal, o drawdown operável em tempo real, o controle de estratégias correlacionadas e o kill switch persistente fazem parte da política pendente para paper externo. Stops podem sofrer perdas maiores em gaps. O capital inicial dos relatórios é um parâmetro de simulação. [Protocolo paper](PAPER_TRADING_PROTOCOL.md) · [Arquitetura](ARCHITECTURE.md).

Nenhum resultado histórico garante desempenho futuro.
