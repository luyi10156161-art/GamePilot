import json
import uuid
import pymysql
from decimal import Decimal
from config import Config


def _json_default(obj):
    """JSON 序列化兜底转换器"""
    if isinstance(obj, Decimal):
        return float(obj)
    if hasattr(obj, "strftime"):
        return obj.strftime("%Y-%m-%d %H:%M:%S")
    return str(obj)


def _normalize_row(row: dict) -> dict:
    out = {}
    for k, v in row.items():
        if isinstance(v, Decimal):
            out[k] = float(v)
        elif hasattr(v, "strftime"):
            out[k] = v.strftime("%Y-%m-%d %H:%M:%S")
        else:
            out[k] = v
    return out


def _get_conn():
    """获取数据库连接"""
    conf = Config()
    return pymysql.connect(
        host=conf.mysql_host,
        port=conf.mysql_port,
        user=conf.mysql_user,
        password=conf.mysql_password,
        database=conf.mysql_database,
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=True,
    )


def list_products(
    game_name: str = "",
    category: str = "",
    keyword: str = "",
    only_in_stock: bool = False,
    limit: int = 50,
) -> list[dict]:
    """返回平台自营商品列表（字典数组，供 Web 商城接口直接消费）。"""
    sql = (
        "SELECT id, sku, category, game_tag, title, subtitle, original_price, "
        "sale_price, stock, highlights, rating FROM products WHERE 1=1"
    )
    if only_in_stock:
        sql += " AND stock > 0"
    params = []
    if category and category in ("cdkey", "accelerator", "peripheral"):
        sql += " AND category = %s"
        params.append(category)

    if game_name:
        sql += " AND (game_tag LIKE %s OR game_tag = '通用' OR title LIKE %s)"
        like = f"%{game_name}%"
        params.extend([like, like])

    if keyword:
        sql += " AND (title LIKE %s OR highlights LIKE %s OR subtitle LIKE %s OR game_tag LIKE %s)"
        like = f"%{keyword}%"
        params.extend([like, like, like, like])

    sql += " ORDER BY rating DESC, sale_price ASC LIMIT %s"
    params.append(limit)

    conn = _get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            rows = cur.fetchall()
        return [_normalize_row(r) for r in rows]
    finally:
        conn.close()


def query_products(game_name: str = "", category: str = "", keyword: str = "", limit: int = 5) -> str:
    """查询平台自营商品（CDKey / 加速器 / 手柄外设），返回结构化 JSON（供 MCP 代理工具调用）。"""
    rows = list_products(
        game_name=game_name,
        category=category,
        keyword=keyword,
        only_in_stock=True,
        limit=limit,
    )
    return json.dumps({"count": len(rows), "products": rows}, ensure_ascii=False, default=_json_default)


def create_order(username: str, product_id: int) -> dict:
    """创建模拟订单并扣减库存（供前端点击卡片下单调用）。"""
    conn = _get_conn()
    try:
        # 连接默认自动提交，扣库存与写订单必须在同一个事务内完成。
        conn.begin()
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, sku, category, game_tag, title, sale_price, stock FROM products WHERE id = %s",
                (product_id,),
            )
            prod = cur.fetchone()
            if not prod:
                raise ValueError("商品不存在")
            if prod["stock"] <= 0:
                raise ValueError("商品库存已售罄")

            order_no = f"GP{uuid.uuid4().hex[:12].upper()}"
            cur.execute("UPDATE products SET stock = stock - 1 WHERE id = %s AND stock > 0", (product_id,))
            if cur.rowcount == 0:
                raise ValueError("商品库存不足，请刷新重试")
            cur.execute(
                "INSERT INTO orders (order_no, username, product_id, product_title, amount, status) VALUES (%s, %s, %s, %s, %s, 'PAID')",
                (order_no, username, prod["id"], prod["title"], prod["sale_price"]),
            )
            cur.execute("SELECT created_at FROM orders WHERE order_no = %s", (order_no,))
            orow = cur.fetchone()
            order = {
                "order_no": order_no,
                "product_id": prod["id"],
                "sku": prod["sku"],
                "category": prod["category"],
                "game_tag": prod["game_tag"],
                "product_title": prod["title"],
                "amount": float(prod["sale_price"]),
                "status": "PAID",
                "created_at": _json_default(orow["created_at"]) if orow else "",
            }
        conn.commit()
        return order
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def list_orders(username: str, limit: int = 50) -> list[dict]:
    """查询指定用户的历史模拟订单列表（关联商品类别与游戏标签用于前端展示封面）。"""
    conn = _get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    o.id,
                    o.order_no,
                    o.product_id,
                    o.product_title,
                    o.amount,
                    o.status,
                    o.created_at,
                    COALESCE(p.sku, '') AS sku,
                    COALESCE(p.category, 'cdkey') AS category,
                    COALESCE(p.game_tag, '通用') AS game_tag
                FROM orders o
                LEFT JOIN products p ON p.id = o.product_id
                WHERE o.username = %s
                ORDER BY o.id DESC
                LIMIT %s
                """,
                (username, limit),
            )
            rows = cur.fetchall()
        return [_normalize_row(r) for r in rows]
    finally:
        conn.close()
