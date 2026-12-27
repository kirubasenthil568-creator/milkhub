"""
Milk Hub - Production MySQL Connection Pooling & DR Health Helpers.

- Primary database handles all live READ/WRITE operations via MySQLConnectionPool.
- Secondary database is strictly for backup/disaster recovery health checks;
  this module NEVER automatically fails over live writes to the secondary DB.
"""
import os
import logging
from urllib.parse import urlparse
import mysql.connector
from mysql.connector import pooling, Error as MySQLError

logger = logging.getLogger(__name__)

_primary_pool = None


def _parse_bool(val, default=False):
    if val is None:
        return default
    return str(val).strip().lower() in ("true", "1", "yes")


def _build_db_config(prefix="", flask_debug=False):
    """Build a mysql.connector config dict strictly from environment variables."""
    if prefix == "":
        db_url = os.getenv("DATABASE_URL") or os.getenv("MYSQL_URL")
        if db_url:
            parsed = urlparse(db_url)
            cfg = {
                "host": parsed.hostname,
                "port": parsed.port or 3306,
                "user": parsed.username,
                "password": parsed.password,
                "database": parsed.path.lstrip("/"),
                "connection_timeout": int(os.getenv("DB_CONNECT_TIMEOUT", "10")),
            }
            if _parse_bool(os.getenv("DB_SSL_DISABLED"), default=False):
                cfg["ssl_disabled"] = True
            elif os.getenv("DB_SSL_CA"):
                cfg["ssl_ca"] = os.getenv("DB_SSL_CA")
            return cfg

    host = os.getenv(f"{prefix}DB_HOST", "localhost" if prefix == "" else "")
    if not host:
        return None

    password = os.getenv(f"{prefix}DB_PASSWORD")
    if prefix == "" and not password:
        if not flask_debug:
            raise RuntimeError(
                "DB_PASSWORD (or DATABASE_URL) environment variable must be set in production mode."
            )
        password = ""

    cfg = {
        "host": host,
        "port": int(os.getenv(f"{prefix}DB_PORT", "3306")),
        "user": os.getenv(f"{prefix}DB_USER", "root" if prefix == "" else ""),
        "password": password or "",
        "database": os.getenv(f"{prefix}DB_NAME", "milk_hub"),
        "connection_timeout": int(os.getenv("DB_CONNECT_TIMEOUT", "10")),
    }

    ssl_disabled_var = os.getenv(f"{prefix}DB_SSL_DISABLED")
    if ssl_disabled_var is not None and _parse_bool(ssl_disabled_var, default=False):
        cfg["ssl_disabled"] = True
    elif os.getenv(f"{prefix}DB_SSL_CA"):
        cfg["ssl_ca"] = os.getenv(f"{prefix}DB_SSL_CA")

    return cfg


def get_primary_connection(flask_debug=False):
    """
    Borrow a connection from the Primary MySQL connection pool.
    Falls back to a direct connection only if pool initialization fails
    (e.g., transient startup or unsupported option), while always logging errors.
    """
    global _primary_pool
    cfg = _build_db_config(prefix="", flask_debug=flask_debug)

    pool_enabled = _parse_bool(os.getenv("DB_POOL_ENABLED", "true"), default=True)
    if pool_enabled:
        if _primary_pool is None:
            pool_size = max(1, min(32, int(os.getenv("DB_POOL_SIZE", "10"))))
            try:
                _primary_pool = pooling.MySQLConnectionPool(
                    pool_name=os.getenv("DB_POOL_NAME", "milkhub_primary_pool"),
                    pool_size=pool_size,
                    pool_reset_session=True,
                    **cfg,
                )
                logger.info("Initialized MySQL primary connection pool (size=%d)", pool_size)
            except MySQLError as e:
                logger.error("Failed to initialize MySQL primary pool: %s", e)
                raise

        try:
            con = _primary_pool.get_connection()
            if not con.is_connected():
                con.reconnect(attempts=2, delay=1)
            return con
        except MySQLError as e:
            logger.error("Primary MySQL pool checkout error: %s", e)
            raise

    return mysql.connector.connect(**cfg)


def check_secondary_db_health():
    """
    Non-destructive connectivity check for the Secondary (DR/backup) MySQL DB.
    Does NOT modify data and is NEVER used for automatic write failover.
    """
    cfg = _build_db_config(prefix="SECONDARY_", flask_debug=True)
    if not cfg:
        return "not_configured"
    con = None
    cur = None
    try:
        con = mysql.connector.connect(**cfg)
        cur = con.cursor()
        cur.execute("SELECT 1")
        cur.fetchone()
        return "connected"
    except Exception as e:
        logger.warning("Secondary DR MySQL health check failed: %s", e)
        return "unavailable"
    finally:
        if cur:
            try:
                cur.close()
            except Exception:
                pass
        if con:
            try:
                con.close()
            except Exception:
                pass
