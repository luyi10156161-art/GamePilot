import pymysql
from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parent.parent))
from config import Config


def init_mysql():
    conf = Config()
    sql_file = Path(__file__).resolve().parent / "init_mysql.sql"
    sql_content = sql_file.read_text(encoding="utf-8")

    conn = pymysql.connect(
        host=conf.mysql_host,
        port=conf.mysql_port,
        user=conf.mysql_user,
        password=conf.mysql_password,
        charset="utf8mb4",
        autocommit=True,
    )
    try:
        with conn.cursor() as cur:
            for stmt in sql_content.split(";"):
                stmt = stmt.strip()
                if stmt:
                    cur.execute(stmt)
        print("✅ MySQL 数据库、表结构及初始商城数据初始化完成！")
    finally:
        conn.close()

if __name__ == "__main__":
    init_mysql()
