# -*- coding: utf-8 -*-
"""
Extrae datos estructurados de facturas PDF usando un LLM LOCAL (Ollama).
- Sin límites de API, sin internet, 100% gratuito y privado.
- Modelo por defecto : qwen2.5:7b  (ajustar en MODELO si se desea otro)
- Checkpoint        : guarda progreso; si se interrumpe, reanuda solo.
- Resultado         : datos/facturas_extraidas.csv

Requisitos previos:
    1. Instalar Ollama: https://ollama.com/download/windows
    2. Descargar modelo: ollama pull qwen2.5:7b
    3. pip install ollama pdfplumber
"""

import os, sys, json, csv, time, re, argparse
from pathlib import Path
import pdfplumber
import ollama

# ── Configuración ─────────────────────────────────────────────────
FACTURAS_DIR = Path("Facturas/pdfs")
SALIDA_CSV   = Path("datos/facturas_extraidas.csv")
CHECKPOINT   = Path("datos/.checkpoint")

MODELO = "qwen2.5:7b"   # cambiar a qwen2.5:3b si hay poca VRAM

CAMPOS = ["archivo", "fecha", "proveedor", "concepto",
          "valor", "impuestos", "categoria", "moneda"]

PROMPT_SISTEMA = (
    "Eres un asistente experto en contabilidad. "
    "Cuando el usuario te entregue el texto de una factura, "
    "debes responder ÚNICAMENTE con un objeto JSON válido, sin texto adicional, "
    "sin bloques de código, sin explicaciones."
)

PROMPT_USUARIO = """\
Extrae los siguientes campos de esta factura y devuelve SOLO el JSON:

{
  "fecha":      "YYYY-MM-DD (fecha de emisión, null si no aparece)",
  "proveedor":  "nombre de la empresa o tienda que emite la factura",
  "concepto":   "descripción del producto o servicio principal",
  "valor":      número con el total de la factura (solo el número, null si no aparece),
  "impuestos":  número con el monto de impuestos/tax (0 si no aparece),
  "categoria":  "una de: Muebles / Tecnologia / Papeleria / Servicios / Transporte / Alimentos / Otro",
  "moneda":     "USD / COP / EUR / MXN u otro código ISO"
}

TEXTO DE LA FACTURA:
"""

# ── Utilidades ────────────────────────────────────────────────────

def extraer_texto(ruta: Path) -> str:
    with pdfplumber.open(ruta) as pdf:
        partes = [p.extract_text() for p in pdf.pages if p.extract_text()]
    return "\n".join(partes).strip()


def extraer_json_respuesta(texto: str) -> dict:
    """Parsea el JSON de la respuesta; intenta con regex si falla."""
    texto = texto.strip()
    # Limpiar bloques de código
    texto = re.sub(r"```(?:json)?", "", texto).strip("`").strip()
    try:
        return json.loads(texto)
    except json.JSONDecodeError:
        # Intentar extraer el primer objeto JSON que aparezca
        m = re.search(r"\{.*\}", texto, re.DOTALL)
        if m:
            return json.loads(m.group())
        raise


def llamar_llm(texto_factura: str) -> dict:
    resp = ollama.chat(
        model=MODELO,
        messages=[
            {"role": "system", "content": PROMPT_SISTEMA},
            {"role": "user",   "content": PROMPT_USUARIO + texto_factura[:4000]},
        ],
        options={"temperature": 0},   # determinístico para JSON
    )
    return extraer_json_respuesta(resp["message"]["content"])


def verificar_ollama():
    """Comprueba que Ollama esté corriendo y el modelo descargado."""
    try:
        resultado = ollama.list()
        # Compatibilidad con distintas versiones del paquete ollama
        if hasattr(resultado, "models"):
            modelos = [m.model for m in resultado.models]
        else:
            modelos = [m.get("name", m.get("model", "")) for m in resultado.get("models", [])]

        base = MODELO.split(":")[0]
        if not any(base in m for m in modelos):
            print(f"\nERROR: El modelo '{MODELO}' no está descargado.")
            print(f"Ejecuta:  ollama pull {MODELO}")
            sys.exit(1)
    except SystemExit:
        raise
    except Exception as e:
        print(f"\nERROR: Ollama no responde ({e})")
        print("Abre Ollama desde el menú de inicio o la barra de tareas.")
        print("Instálalo si es necesario: https://ollama.com/download/windows")
        sys.exit(1)


# ── Checkpoint ───────────────────────────────────────────────────

def cargar_checkpoint() -> str | None:
    if CHECKPOINT.exists():
        return CHECKPOINT.read_text(encoding="utf-8").strip() or None
    return None

def guardar_checkpoint(nombre: str):
    CHECKPOINT.write_text(nombre, encoding="utf-8")

def borrar_checkpoint():
    if CHECKPOINT.exists():
        CHECKPOINT.unlink()


# ── Pipeline ─────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=0,
                        help="Procesar solo N facturas (0 = todas)")
    args = parser.parse_args()

    verificar_ollama()

    if not FACTURAS_DIR.exists():
        print(f"ERROR: No se encontró la carpeta {FACTURAS_DIR}")
        sys.exit(1)

    SALIDA_CSV.parent.mkdir(exist_ok=True)

    todos = sorted(FACTURAS_DIR.glob("*.pdf"))
    if args.limit > 0:
        todos = todos[:args.limit]
        print(f"MODO TEST: procesando solo {args.limit} facturas\n")
    total = len(todos)
    if total == 0:
        print(f"ERROR: No hay PDFs en {FACTURAS_DIR}")
        sys.exit(1)

    # Reanudar desde checkpoint
    ultimo = cargar_checkpoint()
    if ultimo and ultimo in [a.name for a in todos]:
        inicio   = [a.name for a in todos].index(ultimo) + 1
        archivos = todos[inicio:]
        modo_csv = "a"
        print(f"Reanudando desde factura {inicio + 1}/{total}: {ultimo}\n")
    else:
        archivos = todos
        modo_csv = "w"

    print(f"Modelo          : {MODELO} (local, sin límites)")
    print(f"Facturas totales: {total}")
    print(f"Por procesar    : {len(archivos)}\n")

    errores = 0

    with open(SALIDA_CSV, modo_csv, newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=CAMPOS)
        if modo_csv == "w":
            writer.writeheader()

        for idx, ruta in enumerate(archivos, 1):
            archivo  = ruta.name
            num      = total - len(archivos) + idx
            print(f"[{num:>4}/{total}] {archivo[:55]:<55}", end=" ", flush=True)

            try:
                texto = extraer_texto(ruta)
                if not texto:
                    raise ValueError("PDF sin texto")

                datos          = llamar_llm(texto)
                datos["archivo"] = archivo

                writer.writerow({c: datos.get(c, "") for c in CAMPOS})
                f.flush()
                guardar_checkpoint(archivo)

                print(f"OK   ${datos.get('valor','?')} {datos.get('moneda','')}")

            except Exception as e:
                errores += 1
                fila           = {c: "" for c in CAMPOS}
                fila["archivo"] = archivo
                writer.writerow(fila)
                f.flush()
                print(f"ERR  {str(e)[:55]}")

    borrar_checkpoint()
    ok = len(archivos) - errores
    print(f"\nListo: {ok}/{len(archivos)} facturas extraidas")
    print(f"Archivo: {SALIDA_CSV}")


if __name__ == "__main__":
    main()
