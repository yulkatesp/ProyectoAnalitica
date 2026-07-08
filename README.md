# 📊 Proyecto Integrado de Analítica de Facturas con IA

Sistema completo para procesar automáticamente facturas en PDF, extraer información con IA local (qwen2.5 via Ollama), estructurar datos en SQLite y visualizar análisis avanzados en un dashboard interactivo con segmentación RFM.

---

## 🎯 Características

✅ **Extracción con LLM Local** qwen2.5:7b via Ollama (sin API, 100% privado)  
✅ **Validación automática** con JSON schema  
✅ **Almacenamiento** en base de datos SQLite  
✅ **Dashboard interactivo** con Streamlit + Plotly  
✅ **Segmentación RFM** para clasificar clientes  
✅ **Análisis ejecutivo** generado por IA con hallazgos y recomendaciones  
✅ **Pipeline automático** en PowerShell  

---

## 🚀 Requisitos Previos

1. **Ollama** instalado y ejecutándose
   - Descargar desde: https://ollama.ai
   - Ejecutar modelo: `ollama pull qwen2.5:7b`
   - Iniciar servidor: `ollama serve`

2. **Python 3.10+**

3. **Git** para control de versiones

---

## 🏃 Inicio Rápido

### 1. Clonar el repositorio
```bash
git clone https://github.com/crisveg24/ProyectoAnalitica.git
cd ProyectoAnalitica
```

### 2. Crear entorno virtual
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

### 3. Instalar dependencias
```bash
pip install -r requirements.txt
```

### 4. Ejecutar pipeline completo
```powershell
.\pipeline.ps1
```

Este script ejecuta secuencialmente:
- ✅ Extracción de PDFs con IA
- ✅ Validación y limpieza
- ✅ Almacenamiento en BD
- ✅ Cálculo de métricas RFM

### 5. Visualizar dashboard
```bash
streamlit run src/dashboard.py
```

Accede a: http://localhost:8501

---

## 📋 Flujo de Trabajo Detallado

### Pipeline ETL Completo

```
📄 PDFs → pdfplumber → 🤖 LLM Local → JSON validado → 📊 RFM → 🗄️ SQLite
```

| Paso | Archivo | Función |
|------|---------|---------|
| 1️⃣ **Extracción** | `src/extraction.py` | Lee PDFs y extrae con qwen2.5 via Ollama |
| 2️⃣ **Validación** | `src/validation.py` | Valida esquema JSON y tipos de datos |
| 3️⃣ **Limpieza** | `src/cleaning.py` | Normaliza y corrige inconsistencias |
| 4️⃣ **Segmentación** | `src/rfm_analysis.py` | Calcula métricas RFM (Recency, Frequency, Monetary) |
| 5️⃣ **Almacenamiento** | `src/database.py` | Inserta en SQLite |
| 6️⃣ **Dashboard** | `src/dashboard.py` | Visualización interactiva con análisis IA |

---

## 📁 Estructura del Proyecto

```
├── src/
│   ├── dashboard.py                 # 📊 Dashboard interactivo Streamlit
│   ├── extraction.py                # 🤖 Extracción con Ollama
│   ├── validation.py                # ✅ Validación de datos
│   ├── cleaning.py                  # 🧹 Limpieza y normalización
│   ├── rfm_analysis.py              # 👥 Segmentación RFM
│   └── database.py                  # 🗄️ Gestión SQLite
├── datos/
│   ├── facturas.db                  # Base de datos SQLite
│   └── raw/                         # Datos crudos intermedios
├── Facturas/                        # 📄 Carpeta con PDFs de entrada
├── pipeline.ps1                     # 🔄 Automatización completa
├── requirements.txt                 # 📦 Dependencias Python
├── .env                             # Variables de entorno
├── .gitignore                       # Archivos ignorados en git
├── README.md                        # Este archivo
└── PASO_A_PASO.md                   # Documentación detallada
```

---

## 📊 Dashboard - Pestañas

| Pestaña | Función |
|---------|---------|
| **📊 Resumen General** | KPIs principales, top proveedores, distribución por categoría |
| **📈 Tendencias** | Evolución mensual, trimestral, anual y mapa de calor |
| **👥 Clientes RFM** | Segmentación en 4 categorías (High Value, Leal, En Riesgo, Nuevo) |
| **🤖 Análisis IA** | Informe ejecutivo generado por modelo LLM local |

---

## 🔒 Privacidad y Seguridad

- ✅ **100% Local** - Los datos nunca salen de tu computador
- ✅ **No requiere API externa** - Ollama corre localmente
- ✅ **Datos sensibles protegidos** - `.gitignore` evita subirlos a Git
- ✅ **No hay dependencias en la nube** - Solo Python y Ollama

---

## 🎓 Conceptos Clave

### RFM (Recency, Frequency, Monetary)

Análisis que clasifica clientes según:
- **R (Recency)**: ¿Hace cuánto tiempo compraron? (días)
- **F (Frequency)**: ¿Cuántas veces compraron? (número de compras)
- **M (Monetary)**: ¿Cuánto gastaron en total? (monto)

**Segmentos resultantes:**
- ⭐ **High Value**: Score RFM ≥ 10 (clientes prioritarios)
- 💙 **Leal**: Score RFM 7-9 (cliente establecido)
- ⚠️ **En Riesgo**: Score RFM ≤ 6 + recencia baja (a recuperar)
- 🆕 **Nuevo**: Score RFM bajo + recencia alta (potencial)

---

## 🛠️ Solución de Problemas

### "Error: No se puede conectar a Ollama"
```powershell
# Verifica que Ollama esté ejecutándose
ollama serve

# En otra terminal, descarga y carga el modelo
ollama pull qwen2.5:7b
```

### "Módulo X no encontrado"
```powershell
pip install -r requirements.txt
```

### "No hay datos en el dashboard"
```powershell
# Ejecuta primero el pipeline completo
.\pipeline.ps1
```

### Error en extracción de PDFs
- Verifica que los PDFs estén en la carpeta `Facturas/`
- Asegúrate de que los PDFs no estén dañados
- Revisa los logs en `datos/raw/`

---

## ✨ Tecnologías Utilizadas

- **Python 3.10+** - Lenguaje principal
- **Ollama + qwen2.5:7b** - LLM local (sin API)
- **pdfplumber** - Extracción de texto de PDFs
- **Pandas** - Limpieza y transformación de datos
- **SQLite** - Base de datos
- **Streamlit** - Framework para dashboard
- **Plotly** - Gráficos interactivos
- **PowerShell** - Automatización del pipeline

---

## 📈 Rendimiento

- ⚡ **Extracción**: ~8-12 segundos por factura (con GPU)
- 🔄 **Pipeline completo**: ~2-5 minutos para 50 facturas
- 📊 **Dashboard**: Carga instantánea (datos en caché)

---

## 📝 Archivo de Configuración (.env)

```env
# No es necesario configurar nada
# Ollama se ejecuta en localhost:11434 por defecto
# Si tienes Ollama en otro puerto, puedes agregarlo aquí
OLLAMA_BASE_URL=http://localhost:11434
```


## 🎯 Casos de Uso

- 📊 **Análisis de gastos empresariales** - Control y optimización de costos
- 💼 **Auditoría de proveedores** - Identificar proveedores de alto valor
- 👥 **Segmentación de clientes** - Marketing directo según RFM
- 📈 **Forecasting de gastos** - Predicción de tendencias futuras
- 🔍 **Detección de anomalías** - Facturas inusuales o fraudulentas

---

## 📞 Contacto y Soporte

Para reportar problemas o sugerencias: [Abre un Issue en GitHub](https://github.com/crisveg24/ProyectoAnalitica/issues)

---

## 📄 Licencia

Este proyecto es académico. Libre para usar y modificar.

---

**Última actualización**: 14 de mayo de 2026  
**Versión**: 2.0 (Con IA Local - Ollama)
