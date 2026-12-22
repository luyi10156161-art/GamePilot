"""Run from the project root with PYTHONPATH=. and python tests/integration/check_order_atomicity.py."""
import json
import uuid
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

import pymysql

from services.commerce_service import _get_conn, create_order


def check():
    sku = "QA-" + uuid.uuid4().hex
    with _get_conn() as db, db.cursor() as cur:
        cur.execute(
            "INSERT INTO products (sku,category,game_tag,title,original_price,sale_price,stock) "
            "VALUES (%s,'cdkey','QA','Integration test',1,1,1)", (sku,)
        )
        pid = cur.lastrowid

        def state():
            cur.execute("SELECT stock FROM products WHERE id=%s", (pid,))
            stock = cur.fetchone()["stock"]
            cur.execute("SELECT COUNT(*) AS n FROM orders WHERE product_id=%s", (pid,))
            return [stock, cur.fetchone()["n"]]

        def buy(_):
            try:
                create_order(sku, pid)
                return "created"
            except ValueError as exc:
                if not any(word in str(exc) for word in ("库存不足", "售罄")):
                    raise
                return "sold_out"

        try:
            try:
                # Force MySQL NOT NULL failure after the guarded stock update.
                create_order(None, pid)
            except pymysql.err.IntegrityError as exc:
                if exc.args[0] != 1048 or "username" not in str(exc):
                    raise
            else:
                raise AssertionError("Expected MySQL to reject a NULL username")
            result = {"insert_error": 1048, "after_error_stock_orders": state()}
            if result["after_error_stock_orders"] == [1, 0]:
                with ThreadPoolExecutor(max_workers=3) as pool:
                    result["buyers"] = sorted(pool.map(buy, range(3)))
                result["final_stock_orders"] = state()
        finally:
            cur.execute("DELETE FROM orders WHERE product_id=%s AND username=%s", (pid, sku))
            cur.execute("DELETE FROM products WHERE id=%s AND sku=%s", (pid, sku))
            if cur.rowcount != 1:
                raise RuntimeError("Fixture cleanup failed")
        Path(__file__).with_name("results_atomicity.json").write_text(json.dumps(result, indent=2))
        print(json.dumps(result))
        assert result["after_error_stock_orders"] == [1, 0]
        assert result["buyers"] == ["created", "sold_out", "sold_out"]
        assert result["final_stock_orders"] == [0, 1]


if __name__ == "__main__":
    check()
