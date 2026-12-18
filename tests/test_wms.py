import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import wms


class MiniWmsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmp.name) / "test.db"
        wms.init_db(self.db_path, reset=True)
        self.conn = wms.connect(self.db_path)

    def tearDown(self):
        self.conn.close()
        self.tmp.cleanup()

    def test_receiving_with_divergence_and_putaway_suggestion(self):
        result = wms.receive(
            self.conn,
            document="NF-2001",
            sku="SKU-003",
            expected_qty=30,
            received_qty=27,
            lot="L-SHAM-02",
            expiry_date="2028-06-30",
        )
        self.assertEqual(result["status"], "DIVERGENCIA")
        self.assertEqual(result["divergence"], -3)
        self.assertTrue(result["location_code"].startswith("A-"))

        stock = self.conn.execute(
            "SELECT qty FROM stock WHERE sku='SKU-003' AND lot='L-SHAM-02'"
        ).fetchone()
        self.assertEqual(stock[0], 27)

    def test_duplicate_receipt_is_rejected(self):
        payload = dict(
            document="NF-2002",
            sku="SKU-001",
            expected_qty=10,
            received_qty=10,
            lot="L-CAFE-03",
            expiry_date="2027-12-31",
        )
        wms.receive(self.conn, **payload)
        with self.assertRaises(wms.WmsError):
            wms.receive(self.conn, **payload)

    def test_order_allocates_fefo_and_reserves_stock(self):
        # SKU-001: 48 un. vencem em 2027-03-31 e 60 un. em 2027-08-31.
        result = wms.create_order(
            self.conn,
            customer="Mercado Exemplo",
            items=[{"sku": "SKU-001", "qty": 55}],
        )
        tasks = self.conn.execute(
            "SELECT lot, qty_planned FROM tasks WHERE order_id=? ORDER BY id",
            (result["order_id"],),
        ).fetchall()
        self.assertEqual([(row[0], row[1]) for row in tasks], [
            ("L-CAFE-01", 48),
            ("L-CAFE-02", 7),
        ])
        reserved = self.conn.execute(
            "SELECT SUM(qty_reserved) FROM stock WHERE sku='SKU-001'"
        ).fetchone()[0]
        self.assertEqual(reserved, 55)

    def test_insufficient_stock_does_not_create_order(self):
        before = self.conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
        with self.assertRaises(wms.WmsError):
            wms.create_order(
                self.conn,
                customer="Cliente Sem Saldo",
                items=[{"sku": "SKU-005", "qty": 999}],
            )
        after = self.conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
        self.assertEqual(before, after)

    def test_picking_and_shipping_flow(self):
        order = wms.create_order(
            self.conn,
            customer="Loja Exemplo",
            items=[{"sku": "SKU-004", "qty": 10}],
        )
        task_id = order["task_ids"][0]
        picked = wms.complete_task(self.conn, task_id=task_id)
        self.assertEqual(picked["order_status"], "PRONTO_EXPEDICAO")

        shipped = wms.ship_order(self.conn, order_id=order["order_id"])
        self.assertEqual(shipped["status"], "EXPEDIDO")
        stock = self.conn.execute(
            "SELECT qty, qty_reserved FROM stock WHERE sku='SKU-004'"
        ).fetchone()
        self.assertEqual(tuple(stock), (74, 0))

    def test_picking_shortage_marks_order_for_analysis(self):
        order = wms.create_order(
            self.conn,
            customer="Loja Divergência",
            items=[{"sku": "SKU-002", "qty": 10}],
        )
        result = wms.complete_task(
            self.conn, task_id=order["task_ids"][0], qty_done=8
        )
        self.assertEqual(result["status"], "CONCLUIDA_COM_FALTA")
        self.assertEqual(result["order_status"], "PICKING_COM_FALTA")
        with self.assertRaises(wms.WmsError):
            wms.ship_order(self.conn, order_id=order["order_id"])

    def test_inventory_adjustment_creates_audit_movement(self):
        result = wms.inventory_count(
            self.conn,
            location_code="B-02-02",
            sku="SKU-005",
            lot="L-ARROZ-01",
            counted_qty=33,
            reason="Contagem cíclica de laboratório",
        )
        self.assertEqual(result["difference"], -2)
        movement = self.conn.execute(
            """
            SELECT qty, reference FROM movements
            WHERE movement_type='AJUSTE_INVENTARIO' ORDER BY id DESC LIMIT 1
            """
        ).fetchone()
        self.assertEqual(movement[0], -2)
        self.assertIn("Contagem cíclica", movement[1])

    def test_integration_failure_and_idempotent_reprocess(self):
        event = self.conn.execute(
            "SELECT id FROM integration_events WHERE event_key='ERP-ORDER-DEMO-FAIL'"
        ).fetchone()
        failed = wms.process_integration_event(
            self.conn, event_id=event[0], simulate_failure=True
        )
        self.assertEqual(failed["status"], "FALHA")

        processed = wms.process_integration_event(self.conn, event_id=event[0])
        self.assertEqual(processed["status"], "PROCESSADO")

        again = wms.process_integration_event(self.conn, event_id=event[0])
        self.assertTrue(again["already_processed"])


if __name__ == "__main__":
    unittest.main()
