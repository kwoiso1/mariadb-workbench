
import pymysql
from pymysql.cursors import DictCursor

from app.config import DB_CONFIG

DATABASES = {
    "conventional": "workbench_conventional",
    "native": "workbench_native",
}


def connect(implementation="conventional"):
    if implementation not in DATABASES:
        raise ValueError(
            f"Unknown implementation: {implementation}"
        )

    config = DB_CONFIG.copy()
    config.pop("cursorclass", None)

    return pymysql.connect(
        **config,
        database=DATABASES[implementation],
        cursorclass=DictCursor,
        autocommit=False,
    )
