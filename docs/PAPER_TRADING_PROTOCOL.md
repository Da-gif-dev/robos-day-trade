# Protocolo de paper trading

1. Congele estratégia, commit, contrato, parâmetros, fonte de dados, sessão e os dois perfis de custos. Validar lucro líquido, risco e estabilidade fora da amostra. [Protocolo](RESEARCH.md).
2. Use conta simulada confirmada e contexto de replay ou mercado observado explicitamente rotulado. Antes do teste, registre como desconectar o adaptador de paper, cancelar ordens simuladas e bloquear novas entradas.
3. Compare IDs de intenções, ordens, execuções e cancelamentos. Uma falha de conexão, dados atrasados, saldo divergente ou posição divergente bloqueia novas entradas até reconciliação. Teste gaps, rejeições, execução parcial, sessões especiais e reinício antes de considerar paper persistente.
4. Guarde horário, cache de sessão, exposição, latência observada, diferença entre preço simulado e referência, motivo de rejeição e posição final. Lance divergências por sessão em relatório independente.

O repositório oferece replay local e `PaperBroker`. O adaptador externo de paper, seus testes de falha e as credenciais ainda não estão disponíveis no projeto. A transição para capital real pertence a outro projeto.
