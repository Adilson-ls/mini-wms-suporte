# Roteiro de incidentes WMS

Objetivo: separar problema de processo, cadastro, saldo, aparelho/rede, aplicação e integração antes de alterar qualquer dado.

## Perguntas iniciais para qualquer chamado

- Qual operação parou: recebimento, endereçamento, picking, packing, expedição ou inventário?
- Qual documento/pedido, SKU, lote, endereço, usuário, coletor e horário?
- O problema é de um usuário/aparelho ou de toda a operação?
- Houve mudança recente de cadastro, parâmetro, versão, rede ou integração?
- Qual é a evidência: foto/print, mensagem de erro, log e quantidade física conferida?

## 1. “O saldo existe no ERP, mas não aparece no WMS”

1. Confirmar SKU, filial/depósito, lote, validade e status.
2. Verificar se o recebimento foi confirmado e endereçado.
3. Consultar saldo físico, reservado, bloqueado e disponível.
4. Verificar evento de integração pendente/com falha.
5. Comparar documento de origem e horário entre ERP e WMS.
6. Não ajustar saldo antes de localizar a movimentação que faltou ou duplicou.

## 2. “A tarefa de picking não aparece para o operador”

1. Confirmar se o pedido foi importado e alocado.
2. Verificar saldo disponível e reservas de outros pedidos.
3. Conferir zona, perfil/permissão e fila do operador.
4. Testar com outro usuário/coletor para separar aparelho de regra do sistema.
5. Consultar tarefas pendentes e eventos de integração do pedido.

## 3. “O endereço está vazio, mas o sistema manda separar dele”

1. Parar a separação e registrar a falta; não confirmar quantidade fictícia.
2. Conferir endereços vizinhos e possíveis trocas de etiqueta.
3. Consultar últimas movimentações do SKU/lote/endereço.
4. Verificar inventário, transferência ou picking anterior não confirmado.
5. Abrir contagem/ajuste com motivo e aprovação conforme o processo.

## 4. “O coletor não lê o código de barras”

1. Testar outro código e outro coletor.
2. Limpar lente, conferir iluminação, distância e qualidade da etiqueta.
3. Verificar se o código é 1D/2D e se o leitor está configurado para esse padrão.
4. Confirmar cadastro do código de barras do produto/endereço.
5. Se lê mas não envia: testar Wi-Fi, login, aplicativo e fila offline.

## 5. “A etiqueta não imprime”

1. Conferir energia, papel/ribbon, tampa, sensor e fila de impressão.
2. Imprimir página de teste da impressora.
3. Verificar IP/rede ou USB, driver e impressora selecionada no WMS.
4. Conferir modelo de etiqueta e linguagem/comandos, como ZPL.
5. Testar outro usuário/terminal para separar permissão de infraestrutura.

## 6. “O pedido foi expedido, mas o ERP não baixou”

1. Localizar o evento de expedição e sua chave única.
2. Verificar status, tentativas, erro e horário.
3. Confirmar se o ERP recebeu a mensagem e rejeitou por cadastro/regra fiscal.
4. Reprocessar o mesmo evento; não criar expedição duplicada.
5. Validar saldo e documento nos dois sistemas após o reprocessamento.

## 7. “Recebimento duplicado”

1. Comparar documento, fornecedor, SKU, lote e quantidade.
2. Verificar se foi reenvio de integração ou lançamento manual repetido.
3. Consultar movimentações e eventos com a mesma chave.
4. Bloquear o saldo excedente até a análise, se o processo permitir.
5. Corrigir pela rotina oficial de estorno/ajuste, mantendo auditoria.

## Registro mínimo do atendimento

- sintoma e impacto operacional;
- documento, SKU, lote, endereço, usuário e aparelho;
- evidências e consultas/logs analisados;
- causa provável ou confirmada;
- ação executada e quem autorizou;
- validação com o usuário;
- prevenção: cadastro, treinamento, parâmetro, monitoramento ou correção do sistema.
