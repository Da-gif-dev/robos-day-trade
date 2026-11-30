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

## Critérios para sair do paper trading

1. Backtest com dados fora da amostra, custos e slippage realistas.
2. Walk-forward sem ajuste nos dados usados para avaliação.
3. Paper trading por período representativo, incluindo desconexões e rejeições.
4. Testes de duplicidade, clock, perda de dados e reinício do processo.
5. Conta real com capital mínimo, limites conservadores e supervisão humana.

Nenhum resultado histórico garante desempenho futuro.
