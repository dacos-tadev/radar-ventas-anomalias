# Radar de ventas

Prototipo del **IndesIAHack 2026** (reto de RBE: Burger King, Popeyes y Tim Hortons) que detecta **anomalías y cambios
de tendencia en las ventas diarias** de 541 restaurantes y canal (sala, domicilio, autoking), las explica con una capa
estadística + IA generativa controlada y las muestra en un panel web para dirección y gerentes.

## Demo

[![Demo del Radar de ventas: el asistente explica una caída y recomienda qué hacer](docs/demo-preview.gif)](docs/demo-radar-ventas.mp4)

▶️ [Ver el vídeo completo (70 s)](docs/demo-radar-ventas.mp4): entrada como dirección, resumen de la semana, mapa,
tabla de alertas, gráfica, asistente con IA y botones «Útil / Falsa alarma».

## Problema

Con cientos de locales y tres canales, nadie puede revisar a mano cada día de ventas. Hace falta saber **qué día y en
qué local/canal pasó algo raro**, si es real o ruido, si afecta a un local o a toda la zona y **qué hacer**, sin que la
explicación invente cifras.

## Arquitectura

```
datos/entrada/ (dataset del reto)
   │
   ├─► modelo/detector.py ──► datos/anomalias.csv (+ anomalias_detalle.csv)
   │      gradient boosting walk-forward + base de la mediana del mismo día de la semana
   │
   ├─► pipeline/exportar_datos.py ──► web/datos/datos_reales.js, ventas.js
   ├─► pipeline/informe_semanal.py ─► informes/ y web/datos/informe_datos.js
   │
   └─► backend/servidor.py (opcional, para la IA)
          capa_estadistica.py: hechos calculados (lo normal, coherencia, zona, persistencia, festivos)
          asistente.py: contexto saneado → IA → validación estricta → plantilla si falla
                 │
                 ▼
       web/index.html (panel: alertas, mapa, gráfica, informe semanal, asistente)
```

```
├── datos/entrada/   dataset del reto (ventas, calendario, restaurantes) — no incluido por tamaño
├── datos/           anomalias.csv (6 columnas del reto) + anomalias_detalle.csv (sus cifras)
├── modelo/          detector.py: genera las alertas
├── pipeline/        convierten los CSV en datos para la web y el informe semanal
├── informes/        salida del informe semanal (CSV y Markdown)
├── web/             la aplicación (HTML/JS/CSS); web/datos/ lo generan los scripts
├── backend/         servidor local, capa estadística y asistente con IA
└── tests/           pruebas con un dataset sintético (no necesitan los datos reales)
```

El servidor solo sirve la carpeta `web/`: los CSV, el código Python y el `.env` no son accesibles desde el navegador.

## Instalación

Requisitos: **Python 3.10+** (probado con 3.12).

```
pip install -r requirements.txt     # pandas, requests y scikit-learn (este solo para el detector)
```

El repositorio incluye los datos ya generados (alertas, `web/datos/*.js` e informes), así que **la demo funciona nada
más clonar** con doble clic en `web/index.html`. Para regenerarlos hace falta el dataset original del reto (54 MB, no
incluido por tamaño): copia `ventas_diarias.csv`, `calendario.csv` y `restaurantes.csv` en `datos/entrada/`.

Para la IA (opcional): copia `.env.example` como `.env` y pon tu `GEMINI_API_KEY` o tu `ANTHROPIC_API_KEY` (ver punto 8).

## Ejecución

```
python modelo/detector.py              # 1. alertas -> datos/anomalias.csv   (~10-20 min)
python pipeline/exportar_datos.py      # 2. -> web/datos/datos_reales.js y ventas.js   (~10 s)
python pipeline/informe_semanal.py     # 3. -> informes/ y web/datos/informe_datos.js   (~30 s)
```

- **Sin IA:** doble clic en `web/index.html`. Todo funciona; el asistente usa plantillas y muestra el aviso "Sin IA".
- **Con IA:** `python backend/servidor.py` y abrir **http://localhost:8000** (ver punto 8).

Tests (sin red, sin clave y sin el dataset real, ~10 s):
```
python -m unittest discover -s tests -v
```

## Limitaciones

- **Prototipo de hackathon:** el login es de demostración (usuarios en `app.js`), sin seguridad real; los teléfonos
  son de ejemplo.
- **Ventas escaladas por el reto:** los porcentajes son reales, pero los euros no se pueden comparar entre locales.
- **Las alertas son de nuestro modelo**, no la verdad oficial; no hay etiquetas para medir precisión y recall.
- **"Lo normal" y la media de 8 semanas incluyen la temporada**, y coincidir con un festivo no demuestra la causa
  (por eso va como hipótesis).
- **Deuda técnica conocida — `web/app.js`:** ~600 líneas con estado global compartido y HTML construido como texto.
  Funciona, pero no tiene tests de navegador; antes de refactorizarlo habría que añadirlos (p. ej. Playwright).
- Más detalle de los datos en el punto 7.

---

# Guía detallada

## 0. La aplicación

### Entrar (login de demostración)
| Perfil | Usuario | Contraseña | Qué ve |
|---|---|---|---|
| Dirección | `director` | `director` | todos los restaurantes, el mapa y el informe semanal de toda España |
| Gerente | el código de su restaurante, p. ej. `R431` | `gerente` | solo su restaurante y el informe semanal de su provincia |

Es un login de demostración: los usuarios están en `app.js` (bloque "LOGIN") y todos los datos están en el ordenador,
así que **no es seguridad real**. En un producto de verdad iría contra un servidor.

### Cómo es la pantalla (cabe en una pantalla de portátil, sin scroll)
- **Barra de arriba:** la semana (‹ ›), el desplegable **Provincia** (con buscador de provincias y locales; las provincias
  van de más a menos alertas, con sus caídas en rojo y subidas en verde; al pulsar una se ven sus locales), el desplegable
  **Filtros** (día, canal, gravedad), **Alertas | Informe semanal**, el usuario y el
  botón naranja **☰ Asistente**. No hay predicción: el modelo mira días pasados.
- **Resumen de la semana** en 2 cifras grandes, pensadas para dirección: **caídas graves** (score > 0,9) y
  **ventas perdidas por caídas** (suma de lo vendido − lo normal en las caídas, en € del dataset, orientativo porque el
  reto escala las ventas de cada local).
- **Izquierda:** las 2 cifras, el **mapa de España** (cada provincia con el color de su peor alerta; al pulsarla se filtra
  todo por esa provincia) y, debajo, la gráfica de ventas diarias del local y canal de la alerta elegida.
- **Derecha (toda la altura):** la **tabla de alertas**, una fila por día con alerta (local, día, canal, variación,
  diferencia en €, score), con sus propios filtros: **canal, día, provincia, diferencia** (más de 500 / 1.000 / 5.000 €)
  y **ordenar por** prioridad (caídas primero), mayor pérdida, mayor ganancia o día. Canal, día y provincia son los mismos
  filtros que los de la barra de arriba. Al pulsar una fila (o un punto de alerta en la gráfica) se abre el asistente con esa alerta.
- **Asistente (se abre al pulsar una alerta, o con la burbuja naranja flotante o el botón ☰). Siempre está ligado a una alerta concreta, que se ve arriba como contexto, y las preguntas son sobre ella:** qué ha pasado (con lo vendido y lo normal), lo que sabemos (texto del modelo, festivos,
  otros canales, locales cercanos), últimos 7 días del local, lo que sospechamos y qué haría. Botón **📞 Teléfono**, **Útil / Falsa alarma** y preguntas: "¿Ha pasado antes?", "¿Y los locales cercanos?", "¿De dónde sale esto?".
- **Informe semanal:** 4 tarjetas (canal que más crece, mejor provincia, la que más cae, alertas) y mapa del canal
  ganador por provincia; al pulsar una provincia, sus 3 canales y una frase.
- **Gerente:** lo mismo pero solo con su restaurante (sin mapa ni árbol de provincias) y el informe de su provincia.

Colores de las alertas: las **caídas** van en **rojo** (score > 0,9), **naranja** (> 0,75) o **amarillo** (> 0,5);
las **subidas** van en **verde** (más oscuro cuanto más alto el score), porque vender más no es un problema. Score ≤ 0,5 = gris
(por defecto se ocultan; se ven con "Todas"). En el mapa y en la lista de locales manda la peor caída; si solo hay subidas, sale en verde.

### La gráfica de ventas
- **Línea negra** = ventas reales de ese restaurante y canal, día a día (`ventas_diarias.csv` del dataset).
- **Zona gris** = **lo normal** para ese día: lo que vendió ese restaurante, en ese canal, **los mismos días de la
  semana de las 4 semanas anteriores** (de mínimo a máximo). Se saltan los
  días que ya son anomalía. Se calcula en la página a partir de las ventas reales, no se inventa.
- **Puntos de color** = los días con alerta en `anomalias.csv` en ese canal (rojo, naranja o amarillo según el score).
  La franja de color suave marca el día de la alerta elegida. Al pasar el ratón se ve el detalle y el festivo, si lo hay. Los euros vienen escalados por el reto (sirven para comparar dentro del mismo local).

### Contacto con el restaurante
En el asistente de cada alerta (perfil Dirección) hay un botón **📞 Teléfono**. El reto no trae teléfonos, así que
usa **+34 000 000 000**, un número inventado que no llama a nadie. **Para poner el número real, escribidlo en
`TELEFONOS`, al principio de `app.js`** (por ejemplo `'R431': '+34 600 123 456',`).

### Regenerar los datos
```
python pipeline/exportar_datos.py    # anomalias.csv + restaurantes.csv + ventas_diarias.csv + calendario.csv
                                    #   -> datos_reales.js y ventas.js   (unos 10 s)
python pipeline/informe_semanal.py   # -> informe_datos.js   (necesita pandas, ~30 s)
```
`mapa.js` (las provincias) ya viene hecho; no hay que tocarlo.

---

## 1. Qué datos entran

Todo lo que usa la aplicación son datos reales. No hay ninguna cifra inventada.

| Archivo | De dónde sale | Qué tiene | Filas | Fechas |
|---|---|---|---|---|
| `datos/entrada/ventas_diarias.csv` | dataset del reto (Dataset-rbe.zip) | ventas, tickets y ticket medio por restaurante, día y canal | 1.377.194 | 01/07/2023 a 30/09/2026 |
| `datos/entrada/calendario.csv` | dataset del reto | festivos de cada provincia y día | 57.024 | 01/07/2023 a 30/09/2026 |
| `datos/entrada/restaurantes.csv` | dataset del reto | los 541 restaurantes, con su provincia | 541 | – |
| `datos/anomalias.csv` | **nuestro modelo** (`modelo/detector.py`) | las alertas: restaurante, canal, fecha, tipo (caída/subida), score y explicación | 10.373 | 05/08/2023 a 30/09/2026 |

Columnas de cada uno:
- `ventas_diarias.csv`: `restaurante_id, fecha, canal, ventas, tickets, ticket_medio`. Canales: `sala`, `domicilio`, `autoking`.
- `calendario.csv`: `fecha, comunidad_autonoma, provincia, …, tipo_festivo, fecha_especial, …` (usamos `tipo_festivo` y `fecha_especial`).
- `restaurantes.csv`: `restaurante_id, marca, pais, comunidad_autonoma, provincia, …` (usamos `provincia`).
- `anomalias.csv`: `restaurante_id, canal, fecha, tipo, score, explicacion`.

Dos cosas importantes de los datos:
1. **Las ventas vienen escaladas.** El reto multiplica las ventas de cada restaurante por un número fijo distinto
   para cada uno (para no enseñar las cifras reales). Los porcentajes y las tendencias sí son reales, pero los euros
   no se pueden sumar ni comparar entre restaurantes. Por eso el informe compara **porcentajes**, no euros.
2. **11 restaurantes no tienen provincia** en el dataset. No se pueden poner en ninguna provincia, así que no entran en
   el informe semanal (tienen 220 alertas, que tampoco se cuentan ahí). En la pantalla de alertas por día sí salen.

---

## 2. El flujo de los datos, paso a paso

```
 Dataset del reto                       Nuestro modelo
 ventas_diarias.csv ─┐                   anomalias.csv ─────────────┐
 calendario.csv ─────┤                                              │
 restaurantes.csv ───┤                                              │
                     ▼                                              ▼
     pipeline/informe_semanal.py                     pipeline/exportar_datos.py
                     │                                              │
     ┌───────────────┼──────────────┐                               │
     ▼               ▼              ▼                               ▼
 informes/*.csv  informes/*.md  web/datos/informe_datos.js    web/datos/datos_reales.js
 (para Excel)    (para leer)         │                               │
                                     ▼                               ▼
                    web/index.html: vista Informe semanal ◄──►  web/index.html: vista Alertas
```

Los scripts de Python **calculan**. Las páginas HTML **solo pintan** lo que ya calcularon los scripts
(no calculan ninguna cifra nueva). Los archivos `.js` son el puente: el navegador no puede leer un CSV
directamente desde una carpeta, pero sí un `.js`.

---

## 3. Cómo se usa (cada vez que cambien los datos)

Desde la carpeta del proyecto (o desde cualquier otra: los scripts calculan sus rutas), en una terminal:

```
pip install -r requirements.txt     # solo la primera vez
python pipeline/exportar_datos.py    # anomalias.csv  -> datos_reales.js   (pantalla de alertas)
python pipeline/informe_semanal.py   # todos los CSV  -> informes/ y web/datos/informe_datos.js   (tarda ~30 s)
```

Después, doble clic en `web/index.html`.

Si cambiáis `anomalias.csv` (por ejemplo, la versión final del modelo), hay que volver a ejecutar los **dos** scripts,
porque el informe semanal también cuenta las alertas.

---

## 4. Qué calcula el informe semanal (`pipeline/informe_semanal.py`)

El script está comentado línea a línea. Hace 6 pasos:

1. **Lee los 4 CSV** y pone a cada restaurante su provincia.
2. **Pasa de días a semanas** (de lunes a domingo). Para cada restaurante, canal y semana suma las ventas y los
   tickets y cuenta cuántos días vendió.
3. **Compara cada canal con su propia media.** Para cada restaurante y canal calcula las ventas medias por día de
   sus **8 semanas anteriores**, y mira cuánto ha subido o bajado esta semana en %. Igual con los tickets por día
   y con el ticket medio.
   - Solo cuenta si esta semana vendió **al menos 5 días** y si en las 8 semanas anteriores tiene **al menos 28 días**
     con ventas (si no, no hay base fiable para comparar).
   - Se compara cada restaurante consigo mismo para que el escalado de las ventas no afecte.
4. **Junta por provincia y canal.** Para cada provincia y canal se toma la **mediana** de los % de sus restaurantes
   (la mediana es el valor del medio: un restaurante raro no la mueve). También suma ventas y tickets, calcula qué
   parte de las ventas de la provincia hace cada canal (cuota) y cuenta las alertas de `anomalias.csv`.
5. **Elige el canal ganador y escribe la explicación:**
   - **Canal que mejor funcionó** = el que más ha crecido frente a su propia media (si todos caen, el que menos cae).
     Si empatan, gana el que más vende.
   - **Canal con más ventas** = el que más euros suma. Se da aparte porque casi siempre es sala (es el canal más
     grande) y por sí solo no dice qué ha ido bien esa semana.
   - La **explicación** son 2 o 3 frases que se rellenan con los números calculados, nunca con texto inventado:
     1. quién gana, por cuánto, cómo van los otros canales (y si la ventaja es de menos de 2 puntos, que es casi un empate);
     2. de dónde viene el cambio: si es por **más o menos tickets** (más o menos clientes) o por **ticket medio**
        (más o menos gasto por cliente);
     3. qué pasó esa semana: alertas de nuestro modelo en ese canal y festivos de la provincia (del calendario).
   - La **hipótesis** va aparte y siempre empieza por "Hipótesis:". Es lo que puede explicar el resultado pero
     **los datos no demuestran**: que un festivo cambie el reparto entre canales, que todos los canales caigan por
     temporada, que una subida venga de días anómalos, o que con menos de 3 restaurantes sea casualidad.
6. **Guarda** los resultados (ver punto 5).

Los números que se pueden cambiar (8 semanas, 5 días, 28 días, 2 puntos de empate, 3 restaurantes) están todos
arriba del script, en el bloque "Parámetros".

---

## 5. Qué sale y para qué sirve cada archivo

| Archivo | Qué es | Para qué |
|---|---|---|
| `informes/informe_semanal.csv` | **el informe**: 1 fila por semana y provincia (8.154 filas, 171 semanas × 48 provincias) | abrir en Excel, filtrar por provincia |
| `informes/informe_semanal_detalle.csv` | todas las cifras por semana, provincia **y canal** | comprobar cualquier número del informe |
| `informes/resumen_por_provincia.csv` | cuántas semanas ganó cada canal en cada provincia (todo el periodo) | la foto general para la presentación |
| `informes/informe_ultima_semana.md` | la última semana completa (21–27/09/2026) en texto, con tabla y explicaciones | leer o copiar a la presentación |
| `web/datos/informe_datos.js` | lo mismo que los CSV, para el navegador | vista "Informe semanal" de `index.html` |
| `web/datos/datos_reales.js` | las alertas, los 541 restaurantes, para el navegador | lo abre `index.html` |
| `web/datos/ventas.js` | ventas reales diarias por restaurante y canal | la gráfica de la ficha |
| `web/mapa.js` | contorno de las provincias (fuente: click_that_hood, spain-provinces.geojson) | el mapa |
| `web/index.html` + `app.js` + `estilos.css` | la aplicación | ver punto 0 |
| `backend/` (`servidor.py`, `asistente.py`, `capa_estadistica.py`, `datos_anomalias.py`) | servidor local y asistente con IA generativa | ver punto 8 |
| `requirements.txt`, `.env.example`, `backend/probar_conexion.py` | dependencias, plantilla de la clave (sin clave) y prueba de conexión | ver punto 8 |

Columnas principales de `informe_semanal.csv`:

| columna | significado |
|---|---|
| `semana_inicio`, `semana_fin` | lunes y domingo de la semana |
| `dias_con_datos`, `semana_incompleta` | la primera (junio 2023) y la última (28/09/2026, solo 3 días) están incompletas |
| `restaurantes` | restaurantes de la provincia con ventas esa semana |
| `canal_mejor`, `var_mejor_pct` | canal ganador y su variación (%) frente a su media de 8 semanas |
| `ventaja_pp` | puntos que saca al segundo canal |
| `restaurantes_mejor`, `muestra_pequena` | con cuántos restaurantes se calcula; `True` si son menos de 3 |
| `var_sala_pct`, `var_domicilio_pct`, `var_autoking_pct` | variación de cada canal |
| `canal_mas_ventas`, `cuota_canal_mas_ventas_pct` | canal que más vende y su % de las ventas de la provincia |
| `alertas_total`, `alertas_sala`, … | alertas de `anomalias.csv` esa semana |
| `festivos` | festivos de la provincia esa semana (del calendario) |
| `explicacion` | las 2–3 frases sacadas de los números |
| `hipotesis` | lo que no está demostrado, marcado como "Hipótesis:" |

---

## 6. Qué es real y qué no

| Dato | Real o calculado |
|---|---|
| ventas, tickets, ticket medio, festivos, provincias | **reales**, del dataset del reto (las ventas, escaladas) |
| alertas | **salen de nuestro modelo** (`anomalias.csv`), no son la verdad oficial: el jurado tiene las respuestas |
| % frente a la media de 8 semanas, medianas, cuotas, canal ganador | **calculados** a partir de los datos reales, con las reglas del punto 4 |
| explicación del informe semanal | **frases fijas rellenadas con los números calculados** (no es IA generativa) |
| hipótesis | **suposiciones**, marcadas siempre como "Hipótesis:" |
| colores de las alertas | calculados del score: > 0,9 roja, > 0,75 naranja, > 0,5 amarilla |
| "lo normal" en la gráfica | calculado de las ventas reales (mismos días de la semana de las 4 semanas anteriores) |
| teléfonos | **de ejemplo** hasta que se pongan en `TELEFONOS` (app.js) |
| asistente de `index.html` (Qué ha pasado, Causa probable, Recomendación y preguntas escritas) | **IA generativa** si la app se abre con `servidor.py` y hay clave (lleva la etiqueta IA); si no, plantilla de texto con el aviso "Sin IA" |
| botones sugeridos del asistente | siempre calculados con los datos reales (sin IA) |

---

## 7. Limitaciones (para contarlas si preguntan)

- **Euros escalados:** las ventas totales de una provincia son la suma de cifras escaladas; sirven para la cuota
  de cada canal dentro de la provincia, pero no como euros reales.
- **La media de 8 semanas incluye la temporada.** En septiembre casi todos los canales "caen" porque se comparan con
  julio y agosto. Por eso el informe dice qué canal funciona **mejor que los otros**, aunque todos caigan.
- **Provincias pequeñas:** en 2.414 de las 8.154 filas el ganador se calcula con menos de 3 restaurantes (marcado ⚠️).
- **Ganadores muy igualados:** en todo el periodo domicilio gana 2.896 semanas-provincia, sala 2.866 y autoking 2.104.
  Muchas semanas la diferencia es de pocos puntos (columna `ventaja_pp`).
- **288 filas sin ganador:** semanas del principio (sin 8 semanas de historia) y la última semana (solo 3 días).
- **Las alertas son de nuestro modelo**, así que si el modelo se equivoca, el recuento de alertas también.
- **Coincidir no es causar:** que haya un festivo o una alerta la misma semana no demuestra que sea la causa. Por eso
  va como hipótesis.


---

## 8. Asistente con IA generativa (servidor local)

### Qué hace falta
1. **Python 3.10 o más** y las dependencias: `pip install -r requirements.txt`.
2. **La clave de la API**, que **no está en el código ni en el repositorio**. Vale una de **Google Gemini**
   (`GEMINI_API_KEY`, gratis en https://aistudio.google.com/apikey) o de **Claude** (`ANTHROPIC_API_KEY`); si están las
   dos, se usa Gemini. Dos formas de darla (elige una):
   - Variable de entorno: `export ANTHROPIC_API_KEY=...` (Mac/Linux) o `set ANTHROPIC_API_KEY=...` (Windows, cmd).
   - Archivo `.env` en la carpeta del proyecto: copia `.env.example` como `.env` y pon la clave. El `.env` **no se sube**
     (está en `.gitignore`) y el servidor nunca lo sirve al navegador.
3. Opcional: `ASISTENTE_URL_API` y `ASISTENTE_MODELO`. Por defecto, con Gemini: el endpoint compatible con OpenAI de
   Google y `gemini-3.5-flash-lite`; con Claude: `https://api.anthropic.com/v1/messages` y `claude-haiku-5-5` (vale
   cualquier endpoint compatible con la API Messages, p. ej. Azure AI Foundry). Si no los necesitas, no los pongas.

### Cómo se arranca
```
pip install -r requirements.txt
python backend/servidor.py    # o: python backend/servidor.py 8080 para otro puerto
```
y abrir **http://localhost:8000** (no con doble clic: sin servidor no hay IA).
- Comprobar que encuentra la clave: http://localhost:8000/api/estado (`"clave_encontrada": true`; nunca muestra la clave).
- Comprobar la conexión con el modelo sin abrir la app: `python backend/probar_conexion.py` (debe decir `OK -> ...`).
- El servidor solo escucha en `127.0.0.1` (no se ve desde otros equipos) y no sirve archivos `.py` ni `.env`.

### Cómo se conecta con la app
| Pieza | Qué hace |
|---|---|
| `servidor.py` | sirve la app y expone `GET /api/estado`, `POST /api/explicar` (explicación de la alerta) y `POST /api/preguntar` (preguntas escritas) |
| `asistente.py` | prompts, llamada al modelo (API Messages), lectura de la clave y plantilla de respaldo si la IA falla |
| `datos_anomalias.py` | lee `anomalias.csv` y busca la fila de la alerta seleccionada |
| `probar_conexion.py` | prueba mínima de la clave y del endpoint |
| `app.js` (`explicar` y bloque "IA GENERATIVA") | al abrir una alerta llama a `/api/explicar` y pinta las 3 secciones; el texto escrito en el chat va a `/api/preguntar` |

**El asistente siempre está ligado a la alerta seleccionada.** Lo único que se envía al modelo es:
- la fila de esa alerta en `anomalias.csv` (local, canal, fecha, tipo, score, explicación del modelo) y el historial
  de alertas de **ese mismo local** (cuántas, últimas 5, días seguidos), calculado en `asistente.py`;
- lo que el usuario ve en pantalla para esa alerta (`alerta_interfaz`): provincia, día, variación %, ventas reales,
  "lo normal" (mín./mediana/máx. de las 4 semanas anteriores), diferencia en €, festivo, otros canales con alerta
  ese día, locales cercanos con la misma alerta y a quién afecta;
- si es dirección o gerente (cambia el tono), y en el chat, la conversación sobre **esa** alerta.

Qué hace cada parte del panel:
- La **cabecera** dice de qué alerta se habla (local, canal, fecha y gravedad).
- Debajo, **solo 3 secciones**: **Qué ha pasado** (lo normal → lo real, % y €), **Causa probable** (hipótesis y
  confianza) y **Recomendación** (una acción del catálogo `ACCIONES`, el paso concreto y 1–3 equipos de `EQUIPOS`).
  Con IA llevan la etiqueta verde *IA generativa*; sin IA, se rellenan con plantillas y los datos reales.
- El texto **no repite** local, canal ni fecha y **nunca nombra un local por su código** ("el local" / "tu local").
- **Botones sugeridos** ("¿Ha pasado antes?", etc.): respuestas calculadas con los datos, sin IA.
- **Preguntas escritas**: las contesta la IA con los datos de la alerta (si no lo sabe con esos datos, lo dice).

Si algo falla, la app no se rompe: sin servidor o sin clave aparece el aviso rojo **"Sin IA"** con lo que falta, y
si el modelo no responde se muestra la plantilla de siempre con el motivo.

---

## 9. Capa estadística y tests (Fase 2)

**Flujo híbrido del asistente:** `anomalias.csv` (detector) → `capa_estadistica.py` (hechos calculados con
`ventas_diarias.csv`, `calendario.csv` y `restaurantes.csv`: lo normal, variación, coherencia con la alerta,
alcance, persistencia y festivo) → `asistente.py` (contexto saneado → IA → validación estricta) → interfaz.
La IA solo redacta; si inventa cifras, usa términos técnicos o sale del catálogo, se reintenta con el motivo
y, si vuelve a fallar, se usa la plantilla (que cumple las mismas reglas).

**Coherencia con la alerta:** la capa estadística mira lo mismo que el detector: ventas, nº de tickets y posición
frente a la zona. Una alerta solo sale como `no_se_confirma` si ninguna de las tres se mueve; `confirmada_por` dice
cuál la confirma.

**Regenerar las alertas** (necesita `scikit-learn`; ~10-20 min):
```
python modelo/detector.py     # -> datos/anomalias.csv y datos/anomalias_detalle.csv
```
Después hay que volver a ejecutar `pipeline/exportar_datos.py` e `pipeline/informe_semanal.py`.

```
python -m unittest discover -s tests -v        # 60 tests, dataset sintético con anomalías inyectadas (~10 s, sin red ni clave)
python pipeline/verificar_capa_estadistica.py   # backtesting con los datos reales: % de alertas que confirman las ventas
```

---

## Licencia

[MIT](LICENSE). Puedes usar, modificar y distribuir el código, también con fines comerciales, siempre que mantengas el
aviso de copyright y menciones al autor. Los datos son del reto IndesIAHack 2026, cedidos por RBE para uso público.
