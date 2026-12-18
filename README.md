# Mini-WMS Suporte

Laboratório de estudo e portfólio sobre **WMS (Warehouse Management System)**, criado para praticar conceitos usados em suporte e implantação de sistemas logísticos.

> **Estado honesto do projeto:** laboratório local com dados fictícios. Não é um WMS comercial, não foi implantado em empresa e não deve controlar estoque real.

## Prints da interface

Dashboard, recebimento, criação de pedido e inventário cíclico:

![Dashboard e operação do Mini-WMS](docs/assets/print-dashboard-operacao.png)

Tarefas de picking FEFO, pedido aguardando separação e integração ERP simulada:

![Picking e integração do Mini-WMS](docs/assets/print-picking-integracao.png)

Saldo por endereço/lote/validade, recebimento com divergência e movimentações de auditoria:

![Saldo e auditoria do Mini-WMS](docs/assets/print-saldo-auditoria.png)

## O que ele demonstra

- recebimento com conferência e registro de divergência;
- sugestão de endereçamento por zona e capacidade;
- saldo por endereço, lote, validade e status;
- reserva de estoque para pedidos;
- picking com estratégia **FEFO** (validade mais próxima primeiro);
- conclusão de tarefa com falta e bloqueio da expedição;
- expedição somente após picking completo;
- inventário cíclico com motivo e trilha de auditoria;
- movimentações rastreáveis;
- eventos de integração com ERP simulados, falha e reprocessamento;
- chave única de evento para evitar duplicidade no reprocessamento;
- consultas SQL e roteiro de diagnóstico para suporte.

## Arquitetura e fluxo

![Diagrama de arquitetura e fluxo do Mini-WMS](docs/assets/diagrama-mini-wms.svg)

Resumo do fluxo:

```text
Fornecedor
   ↓
Recebimento e conferência
   ↓
Endereçamento por zona/capacidade
   ↓
Saldo por endereço + lote + validade
   ↓
Pedido → reserva → tarefas de picking FEFO
   ↓
Conferência/expedição
   ↓
Evento para o ERP simulado
```

## Tecnologias

- Python 3.10+ usando apenas a biblioteca padrão;
- SQLite;
- HTML, CSS e JavaScript sem framework;
- testes com `unittest`.

Não há dependências para instalar.

## Como executar

```bash
python3 server.py
```

Abra:

```text
http://127.0.0.1:8765
```

Para recriar a base fictícia:

```bash
python3 server.py --reset
```

Também é possível reiniciar pela interface, no botão **Reiniciar base demo**.

## Como testar

```bash
python3 -m unittest discover -s tests -v
```

Cenários cobertos:

1. recebimento com divergência e sugestão de endereço;
2. rejeição de recebimento duplicado;
3. alocação FEFO e reserva de saldo;
4. pedido sem saldo sem criar registros parciais;
5. picking e expedição completos;
6. picking com falta;
7. ajuste de inventário com auditoria;
8. falha e reprocessamento idempotente de integração.

## Roteiro rápido de demonstração

1. Receba `NF-1001`, SKU-003, esperado 30 e recebido 27. Observe a divergência e o endereço sugerido na zona de alto giro.
2. Crie um pedido de 55 unidades do SKU-001. O sistema gera duas tarefas: primeiro o lote que vence antes, depois o próximo.
3. Conclua as tarefas e expida o pedido.
4. Faça uma contagem de inventário diferente do saldo e informe o motivo.
5. Na integração, simule uma falha e depois reprocesse o evento.
6. Confira as movimentações e explique como investigaria cada etapa em um chamado de suporte.

## Estrutura

```text
mini-wms-suporte/
├── server.py              # servidor HTTP local e rotas JSON
├── wms.py                 # regras de negócio e acesso ao SQLite
├── static/
│   ├── index.html         # interface
│   ├── styles.css
│   └── app.js
├── tests/
│   └── test_wms.py        # testes automatizados
└── docs/
    ├── assets/
    │   ├── print-dashboard-operacao.png
    │   ├── print-picking-integracao.png
    │   ├── print-saldo-auditoria.png
    │   ├── diagrama-mini-wms.svg
    │   └── diagrama-mini-wms.png
    ├── consultas-sql-suporte.md
    ├── roteiro-incidentes.md
    └── checklist-implantacao.md
```

## Modelo de dados resumido

- `products`: SKU, código de barras, categoria e zona de armazenagem;
- `locations`: endereço, zona e capacidade;
- `stock`: saldo físico, reservado, lote, validade e status;
- `receipts`: documento, esperado, recebido e divergência;
- `orders` e `order_items`: pedido e quantidades solicitadas/separadas;
- `tasks`: tarefas operacionais de picking;
- `movements`: trilha de auditoria;
- `integration_events`: fila simulada de mensagens para o ERP.

## Limitações conscientes

- autenticação e perfis de usuário não foram implementados;
- não há leitura real de coletor/RF, impressora Zebra ou RFID;
- a integração com ERP é simulada por eventos locais;
- não há cálculo fiscal, onda avançada, cross-docking ou automação WCS/WES;
- a interface é uma ferramenta de laboratório, não uma tela operacional de produção.

Essas limitações são parte do aprendizado: cada uma pode virar uma próxima etapa documentada, sem apresentar o laboratório como experiência profissional em WMS comercial.

## Autor

Adilson de Lima Santos — projeto de estudo voltado a suporte/implantação de TI e sistemas logísticos.

## Licença

MIT. Veja `LICENSE`.
