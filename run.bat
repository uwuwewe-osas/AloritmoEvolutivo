@echo off
echo ========================================
echo Optimizacion de Puentes con Algoritmos Geneticos
echo ========================================
echo.

echo [1/2] Instalando dependencias de Python...
pip install -r requirements.txt
echo.

echo [2/2] Iniciando servidor...
echo El servidor estara disponible en: http://localhost:8000
echo Presiona Ctrl+C para detener el servidor
echo.

python -m uvicorn backend.server:app --reload --host 0.0.0.0 --port 8000
