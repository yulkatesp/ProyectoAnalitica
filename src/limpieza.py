# -*- coding: utf-8 -*-
"""
Limpia y normaliza los datos extraídos de las facturas.
Entrada:  datos/facturas_extraidas.csv
Salida:   datos/facturas_limpias.csv
"""

import sys
from pathlib import Path
import pandas as pd
from dateutil import parser as dateparser

ENTRADA = Path("datos/facturas_extraidas.csv")
SALIDA  = Path("datos/facturas_limpias.csv")


def limpiar_numero(valor):
    if pd.isnull(valor):
        return None
    limpio = str(valor).replace(",", "").replace("$", "").strip()
    try:
        return float(limpio)
    except ValueError:
        return None


def normalizar_fecha(valor):
    try:
        return dateparser.parse(str(valor), dayfirst=False).strftime("%Y-%m-%d")
    except Exception:
        return None


def main():
    if not ENTRADA.exists():
        print(f"ERROR: No se encontro {ENTRADA}")
        print("Ejecuta primero: python src/extraccion.py")
        sys.exit(1)

    df = pd.read_csv(ENTRADA, encoding="utf-8")
    filas_originales = len(df)

    # Extraer nombre del cliente desde el nombre de archivo
    # Formato: invoice_NombreCliente_ID.pdf
    def extraer_cliente(archivo):
        try:
            sin_ext = str(archivo).replace(".pdf", "")
            partes  = sin_ext.split("_")
            # Quitar "invoice" al inicio y el ID numérico al final
            nombre  = " ".join(p for p in partes[1:-1] if not p.isdigit())
            return nombre if nombre else "Desconocido"
        except Exception:
            return "Desconocido"
    df["cliente"] = df["archivo"].apply(extraer_cliente)

    # Eliminar filas sin valor
    df = df.dropna(subset=["valor"])

    # Limpiar columnas numéricas
    df["valor"]     = df["valor"].apply(limpiar_numero)
    df["impuestos"] = df["impuestos"].apply(limpiar_numero).fillna(0.0)

    # Eliminar filas donde el valor no pudo parsearse
    df = df[df["valor"].notna()]

    # Normalizar fechas
    df["fecha"] = df["fecha"].apply(normalizar_fecha)

    # Rellenar texto vacío
    for col in ["proveedor", "concepto", "categoria"]:
        df[col] = df[col].fillna("Desconocido").replace("", "Desconocido")

    # Normalizar categorias (unificar variantes)
    CATEGORIAS_VALIDAS = {
        "muebles": "Muebles", "mobiliario": "Muebles",
        "tecnologia": "Tecnología", "tecnología": "Tecnología", "tech": "Tecnología",
        "papeleria": "Papelería", "papelería": "Papelería", "oficina": "Papelería",
        "servicios": "Servicios", "servicio": "Servicios",
        "transporte": "Transporte", "envio": "Transporte", "envío": "Transporte",
        "alimentos": "Alimentos", "comida": "Alimentos",
    }
    def normalizar_categoria(c):
        return CATEGORIAS_VALIDAS.get(str(c).lower().strip(), "Otro")
    df["categoria"] = df["categoria"].apply(normalizar_categoria)

    # Normalizar moneda
    df["moneda"] = df["moneda"].fillna("USD").replace("", "USD")

    SALIDA.parent.mkdir(exist_ok=True)
    df.to_csv(SALIDA, index=False, encoding="utf-8")

    print(f"Filas originales : {filas_originales}")
    print(f"Filas limpias    : {len(df)}")
    print(f"Archivo generado : {SALIDA}")


if __name__ == "__main__":
    main()
