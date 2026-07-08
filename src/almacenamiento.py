# -*- coding: utf-8 -*-
"""
Carga los datos limpios en SQLite.
Entrada:  datos/facturas_limpias.csv
Salida:   datos/facturas.db
"""

import sys
import sqlite3
from pathlib import Path
import pandas as pd

ENTRADA = Path("datos/facturas_limpias.csv")
BD      = Path("datos/facturas.db")


def main():
    if not ENTRADA.exists():
        print(f"ERROR: No se encontro {ENTRADA}")
        print("Ejecuta primero: python src/limpieza.py")
        sys.exit(1)

    df = pd.read_csv(ENTRADA, encoding="utf-8")

    BD.parent.mkdir(exist_ok=True)
    conn   = sqlite3.connect(BD)
    cursor = conn.cursor()

    cursor.execute("DROP TABLE IF EXISTS facturas")
    cursor.execute("""
        CREATE TABLE facturas (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            archivo    TEXT,
            fecha      TEXT,
            proveedor  TEXT,
            concepto   TEXT,
            valor      REAL,
            impuestos  REAL,
            categoria  TEXT,
            moneda     TEXT,
            cliente    TEXT
        )
    """)

    for _, row in df.iterrows():
        cursor.execute(
            "INSERT INTO facturas "
            "(archivo,fecha,proveedor,concepto,valor,impuestos,categoria,moneda,cliente) "
            "VALUES (?,?,?,?,?,?,?,?,?)",
            (row.get("archivo"), row.get("fecha"), row.get("proveedor"),
             row.get("concepto"), row.get("valor"), row.get("impuestos"),
             row.get("categoria"), row.get("moneda"), row.get("cliente"))
        )

    conn.commit()
    conn.close()

    print(f"Registros cargados : {len(df)}")
    print(f"Base de datos      : {BD}")


if __name__ == "__main__":
    main()
