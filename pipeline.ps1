# Pipeline completo: extraccion -> limpieza -> BD -> dashboard
# Ejecutar desde la raiz del proyecto: .\pipeline.ps1

$env:PYTHONIOENCODING = "utf-8"

Write-Host "=== PIPELINE DE ANALITICA DE FACTURAS ===" -ForegroundColor Cyan
Write-Host "Modelo IA: qwen2.5:7b (local, sin API, sin limites)" -ForegroundColor Green

# Activar entorno virtual
if (Test-Path ".\venv\Scripts\Activate.ps1") {
    & ".\venv\Scripts\Activate.ps1"
} else {
    python -m venv venv
    & ".\venv\Scripts\Activate.ps1"
    pip install -q -r requirements.txt
}

# Verificar que Ollama esté corriendo
$ollama = Get-Process ollama -ErrorAction SilentlyContinue
if (-not $ollama) {
    Write-Host "ADVERTENCIA: Ollama no parece estar corriendo." -ForegroundColor Yellow
    Write-Host "Abrelo desde el menu de inicio o la barra de tareas." -ForegroundColor Yellow
    Write-Host "Luego vuelve a ejecutar este script.`n" -ForegroundColor Yellow
    Read-Host "Presiona Enter cuando Ollama este activo"
}

# Paso 1: Extraccion
Write-Host "`n[1/3] Extrayendo datos con LLM local..." -ForegroundColor Yellow
Write-Host "(Esto puede tomar tiempo: ~8-12 segundos por factura en GPU)`n" -ForegroundColor Gray
python src/extraccion.py
if ($LASTEXITCODE -ne 0) { Write-Host "Fallo extraccion" -ForegroundColor Red; exit 1 }

# Paso 2: Limpieza
Write-Host "`n[2/3] Limpiando y normalizando datos..." -ForegroundColor Yellow
python src/limpieza.py
if ($LASTEXITCODE -ne 0) { Write-Host "Fallo limpieza" -ForegroundColor Red; exit 1 }

# Paso 3: Almacenamiento
Write-Host "`n[3/3] Cargando en SQLite..." -ForegroundColor Yellow
python src/almacenamiento.py
if ($LASTEXITCODE -ne 0) { Write-Host "Fallo almacenamiento" -ForegroundColor Red; exit 1 }

Write-Host "`n=== COMPLETADO ===" -ForegroundColor Green
Write-Host "Dashboard: streamlit run src/dashboard.py" -ForegroundColor Cyan
