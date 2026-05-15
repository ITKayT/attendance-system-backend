from typing import Optional

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine

from ..config.database import DatabaseConfig


def get_database_engine(
    dsn: Optional[str] = None,
    timeout: Optional[int] = None,
    **engine_kwargs
) -> Engine:
    if dsn is None:
        dsn = DatabaseConfig.get_dsn()
    
    if timeout is None:
        timeout = DatabaseConfig.get_connection_timeout()
    
    # Merge provided connect_args with timeout
    connect_args = engine_kwargs.pop("connect_args", {})
    connect_args.setdefault("connect_timeout", timeout)
    
    return create_engine(dsn, connect_args=connect_args, **engine_kwargs)