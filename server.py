"""Servidor local do Mini-WMS usando apenas a biblioteca padrão do Python."""

from __future__ import annotations

import argparse
import json
import mimetypes
import re
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

import wms

ROOT = Path(__file__).resolve().parent
STATIC = ROOT / "static"
DEFAULT_DB = ROOT / "mini_wms.db"


class Handler(BaseHTTPRequestHandler):
    db_path = DEFAULT_DB
    server_version = "MiniWMSLab/1.0"

    def log_message(self, format: str, *args) -> None:  # noqa: A002
        print(f"[{self.log_date_time_string()}] {format % args}")

    def send_json(self, payload: dict, status: int = 200) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def read_json(self) -> dict:
        length = int(self.headers.get("Content-Length", "0"))
        if length == 0:
            return {}
        raw = self.rfile.read(length)
        try:
            data = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise wms.WmsError("JSON inválido.") from exc
        if not isinstance(data, dict):
            raise wms.WmsError("O corpo da requisição deve ser um objeto JSON.")
        return data

    def do_GET(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        if path == "/api/snapshot":
            with wms.connect(self.db_path) as conn:
                self.send_json(wms.snapshot(conn))
            return
        if path == "/api/health":
            self.send_json({"status": "ok", "app": "mini-wms-suporte"})
            return

        relative = "index.html" if path == "/" else path.lstrip("/")
        file_path = (STATIC / relative).resolve()
        if STATIC.resolve() not in file_path.parents and file_path != STATIC.resolve():
            self.send_json({"error": "Arquivo não encontrado."}, HTTPStatus.NOT_FOUND)
            return
        if not file_path.is_file():
            self.send_json({"error": "Arquivo não encontrado."}, HTTPStatus.NOT_FOUND)
            return
        body = file_path.read_bytes()
        content_type = mimetypes.guess_type(file_path.name)[0] or "application/octet-stream"
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", f"{content_type}; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        try:
            data = self.read_json()
            with wms.connect(self.db_path) as conn:
                result = self.route_post(conn, path, data)
                conn.commit()
            self.send_json({"ok": True, "result": result})
        except wms.WmsError as exc:
            self.send_json({"ok": False, "error": str(exc)}, HTTPStatus.BAD_REQUEST)
        except (TypeError, ValueError) as exc:
            self.send_json(
                {"ok": False, "error": f"Dado inválido: {exc}"},
                HTTPStatus.BAD_REQUEST,
            )

    def route_post(self, conn, path: str, data: dict) -> dict:
        if path == "/api/receive":
            return wms.receive(
                conn,
                document=str(data.get("document", "")),
                sku=str(data.get("sku", "")),
                expected_qty=int(data.get("expected_qty", 0)),
                received_qty=int(data.get("received_qty", 0)),
                lot=str(data.get("lot", "")),
                expiry_date=data.get("expiry_date") or None,
                location_code=data.get("location_code") or None,
            )
        if path == "/api/orders":
            items = data.get("items") or [
                {"sku": data.get("sku", ""), "qty": data.get("qty", 0)}
            ]
            return wms.create_order(
                conn, customer=str(data.get("customer", "")), items=items
            )
        if path == "/api/inventory":
            return wms.inventory_count(
                conn,
                location_code=str(data.get("location_code", "")),
                sku=str(data.get("sku", "")),
                lot=str(data.get("lot", "")),
                counted_qty=int(data.get("counted_qty", 0)),
                reason=str(data.get("reason", "")),
            )
        if path == "/api/reset":
            conn.close()
            wms.init_db(self.db_path, reset=True)
            return {"status": "BASE_REINICIADA"}

        match = re.fullmatch(r"/api/tasks/(\d+)/complete", path)
        if match:
            qty_done = data.get("qty_done")
            return wms.complete_task(
                conn,
                task_id=int(match.group(1)),
                qty_done=None if qty_done in (None, "") else int(qty_done),
            )
        match = re.fullmatch(r"/api/orders/(\d+)/ship", path)
        if match:
            return wms.ship_order(conn, order_id=int(match.group(1)))
        match = re.fullmatch(r"/api/events/(\d+)/process", path)
        if match:
            return wms.process_integration_event(
                conn,
                event_id=int(match.group(1)),
                simulate_failure=bool(data.get("simulate_failure", False)),
            )
        raise wms.WmsError("Rota não encontrada.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Mini-WMS de laboratório")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--db", default=str(DEFAULT_DB))
    parser.add_argument("--reset", action="store_true", help="recria a base fictícia")
    args = parser.parse_args()

    Handler.db_path = Path(args.db)
    wms.init_db(Handler.db_path, reset=args.reset)
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"Mini-WMS rodando em http://{args.host}:{args.port}")
    print("Pressione Ctrl+C para parar.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServidor encerrado.")


if __name__ == "__main__":
    main()
