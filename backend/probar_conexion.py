"""
probar_conexion.py · Prueba mínima de la clave y del endpoint, con la MISMA llamada que usa el asistente.
Uso:  python backend/probar_conexion.py
Si responde OK, el asistente también funcionará. Si da HTTP 401, el problema es la clave o su recurso.
"""
import sys

import asistente

print(f"URL:    {asistente.URL_API}")
print(f"Modelo: {asistente.MODELO}")
print(f"Clave:  {len(asistente._obtener_clave())} caracteres")
try:
    texto = asistente._post("Responde en español.", [{"role": "user", "content": "Di hola en una frase."}], max_tokens=256)
except Exception as e:  # noqa: BLE001  (se muestra el error y se sale con código 1; no se oculta)
    sys.exit(f"Error: {type(e).__name__}: {e}")
print("OK ->", texto)
