# Checklist de implantação WMS — laboratório

Checklist de estudo para um armazém fictício. Serve para praticar o vocabulário e a sequência de uma implantação, sem afirmar experiência profissional prévia em projeto real.

## Descoberta e desenho

- [ ] Mapear o processo atual (AS IS): recebimento, armazenagem, picking, packing, expedição, inventário e devolução.
- [ ] Desenhar o processo futuro (TO BE) e os pontos de leitura de código de barras.
- [ ] Definir escopo, fora de escopo, premissas, riscos e critérios de aceite.
- [ ] Levantar volumes: SKUs, pedidos/dia, linhas/pedido, picos e sazonalidade.
- [ ] Definir zonas, endereços, capacidade, curva ABC e regras de lote/validade.
- [ ] Mapear integrações com ERP, TMS, e-commerce/OMS, transportadoras e automação.

## Cadastros e parametrização

- [ ] Produtos: SKU, descrição, código de barras, unidade, peso, dimensões e zona.
- [ ] Endereços: código, zona, rua, prédio, nível, capacidade e status.
- [ ] Usuários e perfis: operador, conferente, supervisor, inventário e administrador.
- [ ] Regras: endereçamento, reposição, FEFO/FIFO, onda, prioridade e bloqueio de qualidade.
- [ ] Etiquetas: produto, endereço, volume e expedição.
- [ ] Coletores/RF e impressoras testados na área real de operação.

## Testes e homologação

- [ ] Recebimento correto e com divergência.
- [ ] Endereçamento automático e manual.
- [ ] Pedido com saldo suficiente, insuficiente e dividido em lotes.
- [ ] Picking completo e com falta.
- [ ] Expedição e retorno do status ao ERP.
- [ ] Inventário com diferença positiva e negativa.
- [ ] Falha de integração, reprocessamento e prevenção de duplicidade.
- [ ] Permissões por perfil e trilha de auditoria.
- [ ] Teste com usuários-chave e registro de aceite/UAT.

## Treinamento e go-live

- [ ] Manual curto por função, com fotos/prints e erros comuns.
- [ ] Treinamento prático de operadores, conferentes e supervisores.
- [ ] Carga inicial de saldos conferida por endereço/lote.
- [ ] Plano de corte: horário, responsáveis, congelamento de movimentações e contingência.
- [ ] Canal de suporte e severidades durante o hypercare.
- [ ] Indicadores dos primeiros dias: tarefas pendentes, divergências, acuracidade, pedidos atrasados e falhas de integração.
- [ ] Reunião de estabilização e lista de melhorias pós-go-live.
