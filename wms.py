"""Núcleo do Mini-WMS de laboratório.

Projeto de estudo/portfólio com dados fictícios. Não é um WMS comercial e
não deve ser usado para controlar estoque real.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path


class WmsError(ValueError):
    """Erro de regra de negócio exibível ao usuário."""


def now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def connect(db_path: str | Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


SCHEMA = """
CREATE TABLE IF NOT EXISTS products (
    sku TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    barcode TEXT NOT NULL UNIQUE,
    category TEXT NOT NULL,
    storage_zone TEXT NOT NULL,
    uom TEXT NOT NULL DEFAULT 'UN'
);

CREATE TABLE IF NOT EXISTS locations (
    code TEXT PRIMARY KEY,
    zone TEXT NOT NULL,
    aisle TEXT NOT NULL,
    bay TEXT NOT NULL,
    level TEXT NOT NULL,
    capacity INTEGER NOT NULL CHECK (capacity > 0),
    status TEXT NOT NULL DEFAULT 'ATIVO'
);

CREATE TABLE IF NOT EXISTS stock (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sku TEXT NOT NULL REFERENCES products(sku),
    location_code TEXT NOT NULL REFERENCES locations(code),
    lot TEXT NOT NULL,
    expiry_date TEXT,
    qty INTEGER NOT NULL CHECK (qty >= 0),
    qty_reserved INTEGER NOT NULL DEFAULT 0 CHECK (qty_reserved >= 0),
    status TEXT NOT NULL DEFAULT 'DISPONIVEL',
    UNIQUE (sku, location_code, lot, status)
);

CREATE TABLE IF NOT EXISTS receipts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    document TEXT NOT NULL,
    sku TEXT NOT NULL REFERENCES products(sku),
    expected_qty INTEGER NOT NULL CHECK (expected_qty >= 0),
    received_qty INTEGER NOT NULL CHECK (received_qty >= 0),
    lot TEXT NOT NULL,
    expiry_date TEXT,
    location_code TEXT REFERENCES locations(code),
    status TEXT NOT NULL,
    created_at TEXT NOT NULL,
    UNIQUE (document, sku, lot)
);

CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'AGUARDANDO_PICKING',
    created_at TEXT NOT NULL,
    shipped_at TEXT
);

CREATE TABLE IF NOT EXISTS order_items (
    order_id INTEGER NOT NULL REFERENCES orders(id),
    sku TEXT NOT NULL REFERENCES products(sku),
    qty_requested INTEGER NOT NULL CHECK (qty_requested > 0),
    qty_picked INTEGER NOT NULL DEFAULT 0 CHECK (qty_picked >= 0),
    PRIMARY KEY (order_id, sku)
);

CREATE TABLE IF NOT EXISTS tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    task_type TEXT NOT NULL,
    order_id INTEGER REFERENCES orders(id),
    sku TEXT NOT NULL REFERENCES products(sku),
    from_location TEXT REFERENCES locations(code),
    to_location TEXT,
    lot TEXT,
    qty_planned INTEGER NOT NULL CHECK (qty_planned > 0),
    qty_done INTEGER NOT NULL DEFAULT 0 CHECK (qty_done >= 0),
    status TEXT NOT NULL DEFAULT 'PENDENTE',
    created_at TEXT NOT NULL,
    completed_at TEXT
);

CREATE TABLE IF NOT EXISTS movements (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sku TEXT NOT NULL,
    lot TEXT,
    from_location TEXT,
    to_location TEXT,
    qty INTEGER NOT NULL,
    movement_type TEXT NOT NULL,
    reference TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS integration_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    event_key TEXT NOT NULL UNIQUE,
    event_type TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'PENDENTE',
    attempts INTEGER NOT NULL DEFAULT 0,
    last_error TEXT,
    created_at TEXT NOT NULL,
    processed_at TEXT
);
"""


def init_db(db_path: str | Path, *, reset: bool = False) -> None:
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if reset and path.exists():
        path.unlink()
    with connect(path) as conn:
        conn.executescript(SCHEMA)
        count = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
        if count == 0:
            seed(conn)


def seed(conn: sqlite3.Connection) -> None:
    products = [
        ("SKU-001", "Café torrado 500 g", "789000000001", "Mercearia", "SECO", "UN"),
        ("SKU-002", "Leite UHT 1 L", "789000000002", "Laticínios", "SECO", "UN"),
        ("SKU-003", "Shampoo 350 ml", "789000000003", "Higiene", "ALTO_GIRO", "UN"),
        ("SKU-004", "Detergente 500 ml", "789000000004", "Limpeza", "ALTO_GIRO", "UN"),
        ("SKU-005", "Arroz branco 5 kg", "789000000005", "Mercearia", "SECO", "UN"),
        ("SKU-006", "Chocolate 90 g", "789000000006", "Doces", "REFRIGERADO", "UN"),
    ]
    locations = [
        ("A-01-01", "ALTO_GIRO", "A", "01", "01", 120),
        ("A-01-02", "ALTO_GIRO", "A", "01", "02", 120),
        ("A-02-01", "ALTO_GIRO", "A", "02", "01", 100),
        ("B-01-01", "SECO", "B", "01", "01", 160),
        ("B-01-02", "SECO", "B", "01", "02", 160),
        ("B-02-01", "SECO", "B", "02", "01", 140),
        ("B-02-02", "SECO", "B", "02", "02", 140),
        ("C-01-01", "REFRIGERADO", "C", "01", "01", 80),
        ("C-01-02", "REFRIGERADO", "C", "01", "02", 80),
        ("Q-01-01", "QUALIDADE", "Q", "01", "01", 60),
    ]
    conn.executemany("INSERT INTO products VALUES (?, ?, ?, ?, ?, ?)", products)
    conn.executemany("INSERT INTO locations VALUES (?, ?, ?, ?, ?, ?, 'ATIVO')", locations)

    initial_stock = [
        ("SKU-001", "B-01-01", "L-CAFE-01", "2027-03-31", 48, "DISPONIVEL"),
        ("SKU-001", "B-01-02", "L-CAFE-02", "2027-08-31", 60, "DISPONIVEL"),
        ("SKU-002", "B-02-01", "L-LEITE-01", "2027-02-15", 72, "DISPONIVEL"),
        ("SKU-003", "A-01-01", "L-SHAM-01", "2028-01-31", 90, "DISPONIVEL"),
        ("SKU-004", "A-01-02", "L-DET-01", "2028-05-31", 84, "DISPONIVEL"),
        ("SKU-005", "B-02-02", "L-ARROZ-01", "2027-11-30", 35, "DISPONIVEL"),
        ("SKU-006", "C-01-01", "L-CHOC-01", "2027-04-30", 54, "DISPONIVEL"),
        ("SKU-006", "Q-01-01", "L-CHOC-Q", "2027-04-30", 6, "BLOQUEADO"),
    ]
    conn.executemany(
        """
        INSERT INTO stock (sku, location_code, lot, expiry_date, qty, status)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        initial_stock,
    )
    conn.execute(
        """
        INSERT INTO movements
            (sku, lot, from_location, to_location, qty, movement_type, reference, created_at)
        VALUES ('SKU-001', 'L-CAFE-01', NULL, 'B-01-01', 48, 'SALDO_INICIAL', 'SEED', ?)
        """,
        (now_iso(),),
    )
    create_integration_event(
        conn,
        event_key="ERP-ORDER-DEMO-FAIL",
        event_type="ORDER_IMPORTED",
        payload={"order": "DEMO-FAIL", "source": "ERP fictício"},
        status="FALHA",
        last_error="Timeout simulado ao confirmar importação no ERP.",
    )


def rows(conn: sqlite3.Connection, sql: str, params: tuple = ()) -> list[dict]:
    return [dict(row) for row in conn.execute(sql, params).fetchall()]


def create_integration_event(
    conn: sqlite3.Connection,
    *,
    event_key: str,
    event_type: str,
    payload: dict,
    status: str = "PENDENTE",
    last_error: str | None = None,
) -> int:
    cur = conn.execute(
        """
        INSERT OR IGNORE INTO integration_events
            (event_key, event_type, payload_json, status, attempts, last_error, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            event_key,
            event_type,
            json.dumps(payload, ensure_ascii=False),
            status,
            1 if status == "FALHA" else 0,
            last_error,
            now_iso(),
        ),
    )
    if cur.lastrowid:
        return int(cur.lastrowid)
    return int(
        conn.execute(
            "SELECT id FROM integration_events WHERE event_key = ?", (event_key,)
        ).fetchone()[0]
    )


def location_occupancy(conn: sqlite3.Connection, location_code: str) -> int:
    value = conn.execute(
        "SELECT COALESCE(SUM(qty), 0) FROM stock WHERE location_code = ?",
        (location_code,),
    ).fetchone()[0]
    return int(value)


def suggest_location(conn: sqlite3.Connection, sku: str, qty: int) -> str:
    product = conn.execute(
        "SELECT storage_zone FROM products WHERE sku = ?", (sku,)
    ).fetchone()
    if product is None:
        raise WmsError(f"Produto {sku} não cadastrado.")
    candidates = conn.execute(
        """
        SELECT l.code, l.capacity,
               COALESCE(SUM(s.qty), 0) AS occupied
        FROM locations l
        LEFT JOIN stock s ON s.location_code = l.code
        WHERE l.zone = ? AND l.status = 'ATIVO'
        GROUP BY l.code, l.capacity
        HAVING l.capacity - occupied >= ?
        ORDER BY occupied DESC, l.code
        """,
        (product["storage_zone"], qty),
    ).fetchall()
    if not candidates:
        raise WmsError(
            f"Sem endereço com capacidade para {qty} un. na zona {product['storage_zone']}."
        )
    return str(candidates[0]["code"])


def _validate_location_capacity(
    conn: sqlite3.Connection, location_code: str, additional_qty: int
) -> None:
    location = conn.execute(
        "SELECT capacity, status FROM locations WHERE code = ?", (location_code,)
    ).fetchone()
    if location is None:
        raise WmsError(f"Endereço {location_code} não cadastrado.")
    if location["status"] != "ATIVO":
        raise WmsError(f"Endereço {location_code} não está ativo.")
    occupied = location_occupancy(conn, location_code)
    if occupied + additional_qty > int(location["capacity"]):
        raise WmsError(
            f"Capacidade excedida em {location_code}: "
            f"{occupied}+{additional_qty} > {location['capacity']}."
        )


def receive(
    conn: sqlite3.Connection,
    *,
    document: str,
    sku: str,
    expected_qty: int,
    received_qty: int,
    lot: str,
    expiry_date: str | None = None,
    location_code: str | None = None,
) -> dict:
    document = document.strip().upper()
    sku = sku.strip().upper()
    lot = lot.strip().upper()
    if not document or not lot:
        raise WmsError("Documento e lote são obrigatórios.")
    if expected_qty < 0 or received_qty < 0:
        raise WmsError("Quantidades não podem ser negativas.")
    if conn.execute("SELECT 1 FROM products WHERE sku = ?", (sku,)).fetchone() is None:
        raise WmsError(f"Produto {sku} não cadastrado.")
    duplicate = conn.execute(
        "SELECT id FROM receipts WHERE document = ? AND sku = ? AND lot = ?",
        (document, sku, lot),
    ).fetchone()
    if duplicate:
        raise WmsError("Recebimento duplicado: documento + SKU + lote já processados.")

    destination = None
    if received_qty > 0:
        destination = (location_code or suggest_location(conn, sku, received_qty)).upper()
        _validate_location_capacity(conn, destination, received_qty)

    status = "CONFERIDO" if received_qty == expected_qty else "DIVERGENCIA"
    cur = conn.execute(
        """
        INSERT INTO receipts
            (document, sku, expected_qty, received_qty, lot, expiry_date,
             location_code, status, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            document,
            sku,
            expected_qty,
            received_qty,
            lot,
            expiry_date or None,
            destination,
            status,
            now_iso(),
        ),
    )
    receipt_id = int(cur.lastrowid)

    if received_qty > 0 and destination:
        conn.execute(
            """
            INSERT INTO stock (sku, location_code, lot, expiry_date, qty, status)
            VALUES (?, ?, ?, ?, ?, 'DISPONIVEL')
            ON CONFLICT (sku, location_code, lot, status)
            DO UPDATE SET qty = qty + excluded.qty,
                          expiry_date = COALESCE(excluded.expiry_date, expiry_date)
            """,
            (sku, destination, lot, expiry_date or None, received_qty),
        )
        conn.execute(
            """
            INSERT INTO movements
                (sku, lot, from_location, to_location, qty, movement_type, reference, created_at)
            VALUES (?, ?, 'DOCA', ?, ?, 'RECEBIMENTO', ?, ?)
            """,
            (sku, lot, destination, received_qty, document, now_iso()),
        )

    event_id = create_integration_event(
        conn,
        event_key=f"RECEIPT:{document}:{sku}:{lot}",
        event_type="RECEIPT_CONFIRMED",
        payload={
            "document": document,
            "sku": sku,
            "expected_qty": expected_qty,
            "received_qty": received_qty,
            "lot": lot,
            "location": destination,
            "status": status,
        },
    )
    return {
        "receipt_id": receipt_id,
        "status": status,
        "location_code": destination,
        "divergence": received_qty - expected_qty,
        "integration_event_id": event_id,
    }


def create_order(
    conn: sqlite3.Connection, *, customer: str, items: list[dict]
) -> dict:
    customer = customer.strip()
    if not customer:
        raise WmsError("Cliente é obrigatório.")
    if not items:
        raise WmsError("Pedido sem itens.")

    normalized: dict[str, int] = {}
    for item in items:
        sku = str(item.get("sku", "")).strip().upper()
        qty = int(item.get("qty", 0))
        if qty <= 0:
            raise WmsError("Quantidade do pedido deve ser maior que zero.")
        normalized[sku] = normalized.get(sku, 0) + qty

    # Valida tudo antes de reservar qualquer item: pedido é tudo ou nada.
    allocations: dict[str, list[sqlite3.Row]] = {}
    for sku, qty in normalized.items():
        if conn.execute("SELECT 1 FROM products WHERE sku = ?", (sku,)).fetchone() is None:
            raise WmsError(f"Produto {sku} não cadastrado.")
        available_rows = conn.execute(
            """
            SELECT id, location_code, lot, expiry_date, qty, qty_reserved,
                   qty - qty_reserved AS available
            FROM stock
            WHERE sku = ? AND status = 'DISPONIVEL' AND qty > qty_reserved
            ORDER BY
                CASE WHEN expiry_date IS NULL THEN 1 ELSE 0 END,
                expiry_date ASC,
                location_code ASC
            """,
            (sku,),
        ).fetchall()
        available_total = sum(int(row["available"]) for row in available_rows)
        if available_total < qty:
            raise WmsError(
                f"Saldo insuficiente para {sku}: pedido {qty}, disponível {available_total}."
            )
        allocations[sku] = available_rows

    cur = conn.execute(
        "INSERT INTO orders (customer, status, created_at) VALUES (?, 'AGUARDANDO_PICKING', ?)",
        (customer, now_iso()),
    )
    order_id = int(cur.lastrowid)
    task_ids: list[int] = []

    for sku, qty in normalized.items():
        conn.execute(
            "INSERT INTO order_items (order_id, sku, qty_requested) VALUES (?, ?, ?)",
            (order_id, sku, qty),
        )
        remaining = qty
        for stock_row in allocations[sku]:  # FEFO: validade mais próxima primeiro
            if remaining == 0:
                break
            take = min(remaining, int(stock_row["available"]))
            conn.execute(
                "UPDATE stock SET qty_reserved = qty_reserved + ? WHERE id = ?",
                (take, stock_row["id"]),
            )
            task_cur = conn.execute(
                """
                INSERT INTO tasks
                    (task_type, order_id, sku, from_location, to_location, lot,
                     qty_planned, status, created_at)
                VALUES ('PICKING', ?, ?, ?, 'EXPEDICAO', ?, ?, 'PENDENTE', ?)
                """,
                (
                    order_id,
                    sku,
                    stock_row["location_code"],
                    stock_row["lot"],
                    take,
                    now_iso(),
                ),
            )
            task_ids.append(int(task_cur.lastrowid))
            remaining -= take

    create_integration_event(
        conn,
        event_key=f"ORDER:{order_id}:ALLOCATED",
        event_type="ORDER_ALLOCATED",
        payload={"order_id": order_id, "customer": customer, "items": normalized},
    )
    return {"order_id": order_id, "task_ids": task_ids, "status": "AGUARDANDO_PICKING"}


def complete_task(
    conn: sqlite3.Connection, *, task_id: int, qty_done: int | None = None
) -> dict:
    task = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
    if task is None:
        raise WmsError(f"Tarefa {task_id} não encontrada.")
    if task["status"] != "PENDENTE":
        raise WmsError(f"Tarefa {task_id} já está {task['status']}.")
    done = int(task["qty_planned"] if qty_done is None else qty_done)
    if done < 0 or done > int(task["qty_planned"]):
        raise WmsError("Quantidade separada deve estar entre 0 e a quantidade planejada.")

    stock_row = conn.execute(
        """
        SELECT * FROM stock
        WHERE sku = ? AND location_code = ? AND lot = ? AND status = 'DISPONIVEL'
        """,
        (task["sku"], task["from_location"], task["lot"]),
    ).fetchone()
    if stock_row is None or int(stock_row["qty"]) < done:
        raise WmsError("Saldo físico insuficiente no endereço da tarefa.")

    conn.execute(
        """
        UPDATE stock
        SET qty = qty - ?, qty_reserved = MAX(qty_reserved - ?, 0)
        WHERE id = ?
        """,
        (done, int(task["qty_planned"]), stock_row["id"]),
    )
    status = "CONCLUIDA" if done == int(task["qty_planned"]) else "CONCLUIDA_COM_FALTA"
    conn.execute(
        """
        UPDATE tasks SET qty_done = ?, status = ?, completed_at = ?
        WHERE id = ?
        """,
        (done, status, now_iso(), task_id),
    )
    if task["order_id"] is not None and done:
        conn.execute(
            """
            UPDATE order_items SET qty_picked = qty_picked + ?
            WHERE order_id = ? AND sku = ?
            """,
            (done, task["order_id"], task["sku"]),
        )
    if done:
        conn.execute(
            """
            INSERT INTO movements
                (sku, lot, from_location, to_location, qty, movement_type, reference, created_at)
            VALUES (?, ?, ?, 'EXPEDICAO', ?, 'PICKING', ?, ?)
            """,
            (
                task["sku"],
                task["lot"],
                task["from_location"],
                done,
                f"PEDIDO-{task['order_id']}",
                now_iso(),
            ),
        )

    order_status = None
    if task["order_id"] is not None:
        pending = conn.execute(
            "SELECT COUNT(*) FROM tasks WHERE order_id = ? AND status = 'PENDENTE'",
            (task["order_id"],),
        ).fetchone()[0]
        totals = conn.execute(
            """
            SELECT SUM(qty_requested) AS requested, SUM(qty_picked) AS picked
            FROM order_items WHERE order_id = ?
            """,
            (task["order_id"],),
        ).fetchone()
        if pending == 0:
            order_status = (
                "PRONTO_EXPEDICAO"
                if int(totals["picked"] or 0) == int(totals["requested"] or 0)
                else "PICKING_COM_FALTA"
            )
            conn.execute(
                "UPDATE orders SET status = ? WHERE id = ?",
                (order_status, task["order_id"]),
            )
    return {"task_id": task_id, "status": status, "qty_done": done, "order_status": order_status}


def ship_order(conn: sqlite3.Connection, *, order_id: int) -> dict:
    order = conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
    if order is None:
        raise WmsError(f"Pedido {order_id} não encontrado.")
    if order["status"] != "PRONTO_EXPEDICAO":
        raise WmsError(f"Pedido {order_id} não está pronto para expedição: {order['status']}.")
    conn.execute(
        "UPDATE orders SET status = 'EXPEDIDO', shipped_at = ? WHERE id = ?",
        (now_iso(), order_id),
    )
    items = rows(
        conn,
        "SELECT sku, qty_picked AS qty FROM order_items WHERE order_id = ?",
        (order_id,),
    )
    for item in items:
        conn.execute(
            """
            INSERT INTO movements
                (sku, lot, from_location, to_location, qty, movement_type, reference, created_at)
            VALUES (?, NULL, 'EXPEDICAO', 'CLIENTE', ?, 'EXPEDICAO', ?, ?)
            """,
            (item["sku"], item["qty"], f"PEDIDO-{order_id}", now_iso()),
        )
    event_id = create_integration_event(
        conn,
        event_key=f"ORDER:{order_id}:SHIPPED",
        event_type="ORDER_SHIPPED",
        payload={"order_id": order_id, "customer": order["customer"], "items": items},
    )
    return {"order_id": order_id, "status": "EXPEDIDO", "integration_event_id": event_id}


def inventory_count(
    conn: sqlite3.Connection,
    *,
    location_code: str,
    sku: str,
    lot: str,
    counted_qty: int,
    reason: str,
) -> dict:
    location_code = location_code.strip().upper()
    sku = sku.strip().upper()
    lot = lot.strip().upper()
    reason = reason.strip()
    if counted_qty < 0:
        raise WmsError("Quantidade contada não pode ser negativa.")
    if not reason:
        raise WmsError("Motivo do ajuste de inventário é obrigatório.")
    stock_row = conn.execute(
        """
        SELECT * FROM stock
        WHERE location_code = ? AND sku = ? AND lot = ? AND status = 'DISPONIVEL'
        """,
        (location_code, sku, lot),
    ).fetchone()
    if stock_row is None:
        raise WmsError("Saldo não encontrado para endereço + SKU + lote.")
    if counted_qty < int(stock_row["qty_reserved"]):
        raise WmsError("Contagem menor que a quantidade reservada para picking.")
    _validate_location_capacity(
        conn, location_code, counted_qty - int(stock_row["qty"])
    )
    difference = counted_qty - int(stock_row["qty"])
    conn.execute("UPDATE stock SET qty = ? WHERE id = ?", (counted_qty, stock_row["id"]))
    conn.execute(
        """
        INSERT INTO movements
            (sku, lot, from_location, to_location, qty, movement_type, reference, created_at)
        VALUES (?, ?, ?, ?, ?, 'AJUSTE_INVENTARIO', ?, ?)
        """,
        (sku, lot, location_code, location_code, difference, reason, now_iso()),
    )
    event_id = create_integration_event(
        conn,
        event_key=f"INVENTORY:{location_code}:{sku}:{lot}:{now_iso()}",
        event_type="INVENTORY_ADJUSTED",
        payload={
            "location": location_code,
            "sku": sku,
            "lot": lot,
            "system_qty": int(stock_row["qty"]),
            "counted_qty": counted_qty,
            "difference": difference,
            "reason": reason,
        },
    )
    return {
        "location_code": location_code,
        "sku": sku,
        "lot": lot,
        "system_qty": int(stock_row["qty"]),
        "counted_qty": counted_qty,
        "difference": difference,
        "integration_event_id": event_id,
    }


def process_integration_event(
    conn: sqlite3.Connection, *, event_id: int, simulate_failure: bool = False
) -> dict:
    event = conn.execute(
        "SELECT * FROM integration_events WHERE id = ?", (event_id,)
    ).fetchone()
    if event is None:
        raise WmsError(f"Evento {event_id} não encontrado.")
    if event["status"] == "PROCESSADO":
        return {"event_id": event_id, "status": "PROCESSADO", "already_processed": True}
    attempts = int(event["attempts"]) + 1
    if simulate_failure:
        conn.execute(
            """
            UPDATE integration_events
            SET status = 'FALHA', attempts = ?, last_error = ?, processed_at = NULL
            WHERE id = ?
            """,
            (attempts, "Falha simulada de comunicação com o ERP.", event_id),
        )
        return {"event_id": event_id, "status": "FALHA", "attempts": attempts}
    conn.execute(
        """
        UPDATE integration_events
        SET status = 'PROCESSADO', attempts = ?, last_error = NULL, processed_at = ?
        WHERE id = ?
        """,
        (attempts, now_iso(), event_id),
    )
    return {"event_id": event_id, "status": "PROCESSADO", "attempts": attempts}


def dashboard(conn: sqlite3.Connection) -> dict:
    def scalar(sql: str) -> int:
        return int(conn.execute(sql).fetchone()[0] or 0)

    return {
        "skus": scalar("SELECT COUNT(*) FROM products"),
        "locations": scalar("SELECT COUNT(*) FROM locations WHERE status = 'ATIVO'"),
        "units_available": scalar(
            "SELECT SUM(qty - qty_reserved) FROM stock WHERE status = 'DISPONIVEL'"
        ),
        "units_blocked": scalar("SELECT SUM(qty) FROM stock WHERE status = 'BLOQUEADO'"),
        "pending_tasks": scalar("SELECT COUNT(*) FROM tasks WHERE status = 'PENDENTE'"),
        "orders_waiting": scalar(
            "SELECT COUNT(*) FROM orders WHERE status IN ('AGUARDANDO_PICKING', 'PICKING_COM_FALTA')"
        ),
        "orders_ready": scalar(
            "SELECT COUNT(*) FROM orders WHERE status = 'PRONTO_EXPEDICAO'"
        ),
        "integration_failures": scalar(
            "SELECT COUNT(*) FROM integration_events WHERE status = 'FALHA'"
        ),
        "receipt_divergences": scalar(
            "SELECT COUNT(*) FROM receipts WHERE status = 'DIVERGENCIA'"
        ),
    }


def snapshot(conn: sqlite3.Connection) -> dict:
    return {
        "dashboard": dashboard(conn),
        "products": rows(conn, "SELECT * FROM products ORDER BY sku"),
        "locations": rows(
            conn,
            """
            SELECT l.*, COALESCE(SUM(s.qty), 0) AS occupied,
                   l.capacity - COALESCE(SUM(s.qty), 0) AS free_capacity
            FROM locations l LEFT JOIN stock s ON s.location_code = l.code
            GROUP BY l.code ORDER BY l.code
            """,
        ),
        "stock": rows(
            conn,
            """
            SELECT s.*, p.name AS product_name, s.qty - s.qty_reserved AS available
            FROM stock s JOIN products p ON p.sku = s.sku
            ORDER BY s.location_code, s.sku, s.expiry_date
            """,
        ),
        "receipts": rows(conn, "SELECT * FROM receipts ORDER BY id DESC LIMIT 30"),
        "orders": rows(
            conn,
            """
            SELECT o.*,
                   COALESCE(SUM(oi.qty_requested), 0) AS qty_requested,
                   COALESCE(SUM(oi.qty_picked), 0) AS qty_picked
            FROM orders o LEFT JOIN order_items oi ON oi.order_id = o.id
            GROUP BY o.id ORDER BY o.id DESC LIMIT 30
            """,
        ),
        "tasks": rows(conn, "SELECT * FROM tasks ORDER BY id DESC LIMIT 50"),
        "movements": rows(conn, "SELECT * FROM movements ORDER BY id DESC LIMIT 50"),
        "events": rows(
            conn, "SELECT * FROM integration_events ORDER BY id DESC LIMIT 50"
        ),
    }
