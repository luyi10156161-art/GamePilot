import os
import secrets
from pathlib import Path

import yaml
from dotenv import load_dotenv

from create_logger import get_logger

logger = get_logger("Config")

_PLACEHOLDER_PREFIXES = ("your_", "change_me")

def _env(name: str, default: str = "") -> str:
    """读取字符串环境变量，未设置或为空白时回退 default。"""
    val = os.getenv(name)
    if val is not None and val.strip() != "":
        return val.strip()
    return str(default).strip() if default is not None else ""


def _env_int(name: str, default: int) -> int:
    """读取整数环境变量，未设置或为空白时回退 default。"""
    val = os.getenv(name)
    if val is not None and val.strip() != "":
        return int(val.strip())
    return int(default)


def _clean_secret(value: str) -> str:
    """若仍为模板占位符（如 your_... / change_me...），视为未配置。"""
    clean = (value or "").strip()
    if clean.lower().startswith(_PLACEHOLDER_PREFIXES):
        return ""
    return clean

class Config:
     """全局配置加载类，优先级：系统环境变量 > .env > config.yaml。"""
     _instance = None

     def __new__(cls):
          if cls._instance is None:
               cls._instance = super().__new__(cls)
               cls._instance._load()
          return cls._instance

     def _load(self):
          base_dir = Path(__file__).resolve().parent
          # override=False 保证系统环境变量优先于 .env
          load_dotenv(base_dir / ".env", override=False)

          config_path = base_dir / "config.yaml"
          with open(config_path, "r", encoding="utf-8") as f:
              data = yaml.safe_load(f) or {}

          # LLM 配置
          llm = data["llm"]
          self.main_model = _env("MAIN_MODEL", llm["main_model"])
          self.fast_model = _env("FAST_MODEL", llm["fast_model"])
          self.llm_api_key = _clean_secret(_env("DASHSCOPE_API_KEY", llm.get("api_key", "")))
          self.llm_base_url = _env("LLM_BASE_URL", llm["base_url"])
          self.temperature = float(llm.get("temperature", 0.2))

          if not self.llm_api_key:
              logger.warning("未配置 DASHSCOPE_API_KEY，请在 .env 中填入有效密钥后再调用大模型接口。")

          # Embedding 配置
          emb = data["embeddings"]
          self.embedding_model = _env("EMBEDDING_MODEL", emb["model"])
          self.embedding_dims = _env_int("EMBEDDING_DIMENSIONS", emb["dimensions"])
          self.embedding_api_key = (
                  _clean_secret(_env("EMBEDDING_API_KEY", emb.get("api_key", "")))
                  or self.llm_api_key
          )
          self.embedding_base_url = _env("EMBEDDING_BASE_URL", emb["base_url"])

          # 联网搜索配置
          search = data.get("search", {})
          self.search_provider = _env("SEARCH_PROVIDER", search.get("provider", "tavily"))
          self.search_bocha_api_key = _clean_secret(
              _env("BOCHA_API_KEY", search.get("bocha_api_key", ""))
          )
          self.search_tavily_api_key = _clean_secret(
              _env("TAVILY_API_KEY", search.get("tavily_api_key", ""))
          )
          # MySQL 配置
          mysql = data["mysql"]
          self.mysql_host = _env("MYSQL_HOST", mysql["host"])
          self.mysql_port = _env_int("MYSQL_PORT", mysql["port"])
          self.mysql_user = _env("MYSQL_USER", mysql["user"])
          self.mysql_password = _clean_secret(_env("MYSQL_PASSWORD", mysql.get("password", "")))
          self.mysql_database = _env("MYSQL_DATABASE", mysql["database"])

          # Elasticsearch 配置
          es = data["elasticsearch"]
          self.es_url = _env("ES_URL", es["url"])
          self.es_guide_index = _env("ES_GUIDE_INDEX", es["guide_index"])

          # MCP 与 A2A 服务地址
          svc = data["services"]
          self.external_mcp_url = _env("EXTERNAL_MCP_URL", svc["external_mcp_url"])
          self.business_mcp_url = _env("BUSINESS_MCP_URL", svc["business_mcp_url"])
          self.market_agent_url = _env("MARKET_AGENT_URL", svc["market_agent_url"])
          self.guide_agent_url = _env("GUIDE_AGENT_URL", svc["guide_agent_url"])
          self.commerce_agent_url = _env("COMMERCE_AGENT_URL", svc["commerce_agent_url"])

          # 意图 -> A2A Agent 名称映射表
          self.intent_agent_map = {
              "market": "GameMarketAssistant",
              "hardware": "GameMarketAssistant",
              "guide": "GameGuideAssistant",
              "build": "GameGuideAssistant",
              "commerce": "GameCommerceAssistant",
          }

          # JWT 配置（未配置时生成进程级临时随机密钥，绝不回退硬编码弱密钥）
          jwt_cfg = data["jwt"]
          self.jwt_secret = _clean_secret(_env("JWT_SECRET", jwt_cfg.get("secret", "")))
          if not self.jwt_secret:
              self.jwt_secret = secrets.token_urlsafe(32)
              logger.warning("未配置 JWT_SECRET，已生成临时随机密钥（重启后已签发 Token 将失效，建议在 .env 中配置）。")
          self.jwt_algorithm = _env("JWT_ALGORITHM", jwt_cfg["algorithm"])
          self.jwt_expiration_days = _env_int("JWT_EXPIRATION_DAYS", jwt_cfg["expiration_days"])