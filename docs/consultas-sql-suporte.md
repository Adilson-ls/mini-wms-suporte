# Consultas SQL de suporte — Mini-WMS

Consultas de leitura para diagnóstico no SQLite do laboratório. Em ambiente real, consultar antes de alterar, registrar evidências e só corrigir dados com autorização, backup/rollback e validação do processo.

## 1. Saldo disponível por SKU

```sql
SELECT
    sku,
    SUM(qty) AS saldo_fisico,
    SUM(qty_reserved) AS reservado,
    SUM(qty - qty_reserved) AS disponivel
FROM stock
WHERE status = 'DISPONIVEL'
GROUP BY sku
ORDER BY sku;
```

## 2. Onde está um produto, por lote e validade

```sql
SELECT location_code, sku, lot, expiry_date, qty, qty_reserved,
       qty - qty_reserved AS available, status
FROM stock
WHERE sku = 'SKU-001'
ORDER BY expiry_date, location_code;
```

## 3. Tarefas pendentes de picking

```sql
SELECT id, order_id, sku, from_location, lot, qty_planned, created_at
FROM tasks
WHERE status = 'PENDENTE'
ORDER BY created_at, id;
```

## 4. Pedidos aguardando ou com falta

```sql
SELECT o.id, o.customer, o.status,
       SUM(oi.qty_requested) AS solicitado,
       SUM(oi.qty_picked) AS separado
FROM orders o
JOIN order_items oi ON oi.order_id = o.id
WHERE o.status IN ('AGUARDANDO_PICKING', 'PICKING_COM_FALTA')
GROUP BY o.id, o.customer, o.status
ORDER BY o.id;
```

## 5. Recebimentos com divergência

```sql
SELECT document, sku, expected_qty, received_qty,
       received_qty - expected_qty AS diferenca,
       lot, location_code, created_at
FROM receipts
WHERE status = 'DIVERGENCIA'
ORDER BY created_at DESC;
```

## 6. Histórico de movimentações de um SKU/lote

```sql
SELECT created_at, movement_type, from_location, to_location, qty, reference
FROM movements
WHERE sku = 'SKU-001' AND lot = 'L-CAFE-01'
ORDER BY created_at, id;
```

## 7. Eventos de integração com falha

```sql
SELECT id, event_key, event_type, attempts, last_error, created_at
FROM integration_events
WHERE status = 'FALHA'
ORDER BY created_at;
```

## 8. Endereços próximos da capacidade

```sql
SELECT
    l.code,
    l.zone,
    l.capacity,
    COALESCE(SUM(s.qty), 0) AS occupied,
    l.capacity - COALESCE(SUM(s.qty), 0) AS free_capacity
FROM locations l
LEFT JOIN stock s ON s.location_code = l.code
GROUP BY l.code, l.zone, l.capacity
ORDER BY free_capacity ASC, l.code;
```

## 9. Saldo bloqueado

```sql
SELECT location_code, sku, lot, expiry_date, qty
FROM stock
WHERE status = 'BLOQUEADO'
ORDER BY location_code, sku;
```

## 10. Conferência rápida de consistência

Reservas maiores que o saldo físico indicam inconsistência para investigar:

```sql
SELECT *
FROM stock
WHERE qty_reserved > qty OR qty < 0 OR qty_reserved < 0;
```
