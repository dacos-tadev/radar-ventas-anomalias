# Informe semanal de canales por provincia
Semana del 2026-09-21 al 2026-09-27. Generado por `pipeline/informe_semanal.py` con datos reales de `ventas_diarias.csv`, `calendario.csv`, `restaurantes.csv` y `anomalias.csv`.

**Cómo leerlo:** el canal ganador es el que más ha crecido frente a su propia media de las 8 semanas anteriores (mediana de los restaurantes de la provincia). Las ventas del dataset están escaladas, así que se comparan porcentajes, no euros. Lo marcado como *Hipótesis* no está demostrado por los datos.

| Provincia | Canal ganador | Variación | Sala | Domicilio | Autoking | Más ventas | Alertas |
|---|---|---|---|---|---|---|---|
| Alava | Domicilio | -7 % | -12 % | -7 % | -10 % | Sala (57 %) | 0 |
| Albacete | Domicilio | -10 % | -30 % | -10 % | -20 % | Sala (67 %) | 0 |
| Alicante | Autoking | -15 % | -32 % | -21 % | -15 % | Sala (64 %) | 3 |
| Almeria | Domicilio | -13 % | -22 % | -13 % | -18 % | Sala (60 %) | 1 |
| Asturias | Domicilio | -2 % | -18 % | -2 % | -7 % | Sala (63 %) | 0 |
| Avila | Domicilio ⚠️ | -5 % | -20 % | -5 % | -9 % | Sala (67 %) | 0 |
| Badajoz | Domicilio | 0 % | -5 % | 0 % | -3 % | Sala (72 %) | 0 |
| Baleares | Autoking | -5 % | -18 % | -12 % | -5 % | Sala (76 %) | 1 |
| Barcelona | Autoking | -2 % | -12 % | -9 % | -2 % | Sala (69 %) | 4 |
| Burgos | Domicilio ⚠️ | -13 % | -36 % | -13 % | -16 % | Sala (60 %) | 1 |
| Caceres | Domicilio | +17 % | -14 % | +17 % | -12 % | Sala (64 %) | 0 |
| Cadiz | Domicilio | -14 % | -21 % | -14 % | -17 % | Sala (59 %) | 2 |
| Cantabria | Domicilio | -9 % | -30 % | -9 % | -13 % | Sala (64 %) | 0 |
| Castellon | Domicilio | -14 % | -19 % | -14 % | -16 % | Sala (63 %) | 0 |
| Ciudad Real | Autoking | 0 % | -12 % | -14 % | 0 % | Sala (61 %) | 0 |
| Cordoba | Autoking | -4 % | -6 % | -4 % | -4 % | Sala (57 %) | 1 |
| Cuenca | Domicilio ⚠️ | +38 % | -15 % | +38 % | -6 % | Sala (64 %) | 0 |
| Girona | Autoking | -13 % | -41 % | -14 % | -13 % | Sala (74 %) | 0 |
| Granada | Sala | -5 % | -5 % | -12 % | -8 % | Sala (56 %) | 3 |
| Guadalajara | Autoking | +3 % | -9 % | -1 % | +3 % | Sala (60 %) | 0 |
| Guipuzcoa | Autoking | -2 % | -24 % | -5 % | -2 % | Sala (67 %) | 0 |
| Huelva | Domicilio | -8 % | -11 % | -8 % | -9 % | Sala (59 %) | 1 |
| Jaen | Autoking ⚠️ | -5 % | -11 % | -7 % | -5 % | Sala (58 %) | 0 |
| La Coruna | Domicilio | -7 % | -16 % | -7 % | -9 % | Sala (65 %) | 1 |
| La Rioja | Domicilio | +19 % | -19 % | +19 % | -4 % | Sala (63 %) | 0 |
| Las Palmas | Domicilio | -9 % | -26 % | -9 % | -26 % | Sala (76 %) | 0 |
| Leon | Domicilio ⚠️ | +6 % | -21 % | +6 % | -1 % | Sala (65 %) | 0 |
| Lleida | Domicilio ⚠️ | +4 % | -12 % | +4 % | -3 % | Sala (68 %) | 0 |
| Lugo | Autoking ⚠️ | -4 % | -8 % | -5 % | -4 % | Sala (55 %) | 0 |
| Madrid | Autoking | +5 % | +1 % | 0 % | +5 % | Sala (61 %) | 10 |
| Malaga | Autoking | -19 % | -28 % | -21 % | -19 % | Sala (71 %) | 0 |
| Melilla | Autoking ⚠️ | -10 % | -13 % | -14 % | -10 % | Sala (45 %) | 0 |
| Murcia | Domicilio | -4 % | -11 % | -4 % | -8 % | Sala (61 %) | 0 |
| Navarra | Autoking ⚠️ | +6 % | -16 % | +2 % | +6 % | Sala (56 %) | 0 |
| Ourense | Domicilio ⚠️ | -2 % | -18 % | -2 % | -12 % | Sala (61 %) | 0 |
| Palencia | Autoking ⚠️ | +1 % | -28 % | -2 % | +1 % | Sala (60 %) | 0 |
| Pontevedra | Domicilio | -15 % | -21 % | -15 % | -25 % | Sala (68 %) | 0 |
| Salamanca | Domicilio | +1 % | -8 % | +1 % | 0 % | Sala (69 %) | 0 |
| Segovia | Domicilio ⚠️ | +2 % | -15 % | +2 % | -6 % | Sala (72 %) | 0 |
| Sevilla | Domicilio | -1 % | -6 % | -1 % | -2 % | Sala (59 %) | 0 |
| Tarragona | Autoking | -18 % | -35 % | -28 % | -18 % | Sala (64 %) | 2 |
| Tenerife | Domicilio | -2 % | -20 % | -2 % | -8 % | Sala (73 %) | 1 |
| Toledo | Domicilio | 0 % | -5 % | 0 % | -7 % | Sala (64 %) | 2 |
| Valencia | Autoking | -8 % | -11 % | -14 % | -8 % | Sala (63 %) | 0 |
| Valladolid | Domicilio | +2 % | -10 % | +2 % | 0 % | Sala (72 %) | 0 |
| Vizcaya | Autoking | -6 % | -18 % | -11 % | -6 % | Sala (66 %) | 0 |
| Zamora | Domicilio ⚠️ | +4 % | -18 % | +4 % | -10 % | Sala (61 %) | 0 |
| Zaragoza | Autoking | +8 % | -11 % | +3 % | +8 % | Sala (66 %) | 0 |

⚠️ = menos de 3 restaurantes comparables en ese canal.

## Explicación por provincia

**Alava.** Ningún canal creció frente a su media de las 8 semanas anteriores; domicilio fue el que menos cayó (-7 %, mediana de 4 restaurantes); autoking -10 %, sala -12 %. Por volumen manda sala (57 % de las ventas). En domicilio, el cambio viene sobre todo del número de tickets (-6 %), no del gasto por ticket (ticket medio -2 %). *Hipótesis: como todos los canales se mueven en la misma dirección, el cambio parece general de la provincia (temporada, clima, calendario) y no propio de un canal.*

**Albacete.** Ningún canal creció frente a su media de las 8 semanas anteriores; domicilio fue el que menos cayó (-10 %, mediana de 3 restaurantes); autoking -20 %, sala -30 %. Por volumen manda sala (67 % de las ventas). En domicilio, el cambio viene sobre todo del número de tickets (-10 %), no del gasto por ticket (ticket medio +1 %). *Hipótesis: como todos los canales se mueven en la misma dirección, el cambio parece general de la provincia (temporada, clima, calendario) y no propio de un canal.*

**Alicante.** Ningún canal creció frente a su media de las 8 semanas anteriores; autoking fue el que menos cayó (-15 %, mediana de 23 restaurantes); domicilio -21 %, sala -33 %. Por volumen manda sala (64 % de las ventas). En autoking, el cambio viene sobre todo del número de tickets (-13 %), no del gasto por ticket (ticket medio -7 %). Esta semana nuestro modelo marcó en autoking 3 alertas de caída. *Hipótesis: como todos los canales se mueven en la misma dirección, el cambio parece general de la provincia (temporada, clima, calendario) y no propio de un canal.*

**Almeria.** Ningún canal creció frente a su media de las 8 semanas anteriores; domicilio fue el que menos cayó (-13 %, mediana de 8 restaurantes); autoking -18 %, sala -22 %. Por volumen manda sala (59 % de las ventas). En domicilio, el cambio viene sobre todo del número de tickets (-15 %), no del gasto por ticket (ticket medio -2 %). *Hipótesis: como todos los canales se mueven en la misma dirección, el cambio parece general de la provincia (temporada, clima, calendario) y no propio de un canal.*

**Asturias.** Ningún canal creció frente a su media de las 8 semanas anteriores; domicilio fue el que menos cayó (-2 %, mediana de 3 restaurantes); autoking -7 %, sala -18 %. Por volumen manda sala (63 % de las ventas). En domicilio, el cambio viene sobre todo del gasto por ticket (ticket medio +3 %), más que del número de tickets (-2 %).

**Avila.** Ningún canal creció frente a su media de las 8 semanas anteriores; domicilio fue el que menos cayó (-5 %, mediana de 2 restaurantes); autoking -9 %, sala -20 %. Por volumen manda sala (67 % de las ventas). En domicilio, el cambio viene sobre todo del número de tickets (-3 %), no del gasto por ticket (ticket medio -2 %). *Hipótesis: con solo 2 restaurantes el resultado puede ser casualidad.*

**Badajoz.** Ningún canal creció frente a su media de las 8 semanas anteriores; domicilio fue el que menos cayó (0 %, mediana de 3 restaurantes); autoking -3 %, sala -5 %. Por volumen manda sala (72 % de las ventas). En domicilio, el cambio viene sobre todo del gasto por ticket (ticket medio -3 %), más que del número de tickets (0 %).

**Baleares.** Ningún canal creció frente a su media de las 8 semanas anteriores; autoking fue el que menos cayó (-5 %, mediana de 5 restaurantes); domicilio -12 %, sala -18 %. Por volumen manda sala (76 % de las ventas). En autoking, el cambio viene sobre todo del gasto por ticket (ticket medio -4 %), más que del número de tickets (-2 %).

**Barcelona.** Ningún canal creció frente a su media de las 8 semanas anteriores; autoking fue el que menos cayó (-2 %, mediana de 32 restaurantes); domicilio -9 %, sala -12 %. Por volumen manda sala (69 % de las ventas). En autoking, el cambio viene sobre todo del gasto por ticket (ticket medio -4 %), más que del número de tickets (0 %). Esta semana nuestro modelo marcó en autoking 2 alertas de subida y 1 alerta de caída; hubo festivo en la provincia: 24/09 (local). *Hipótesis: el festivo puede haber cambiado el reparto entre canales.*

**Burgos.** Ningún canal creció frente a su media de las 8 semanas anteriores; domicilio fue el que menos cayó (-13 %, mediana de 1 restaurante); autoking -16 %, sala -36 %. Por volumen manda sala (60 % de las ventas). En domicilio, el cambio viene sobre todo del número de tickets (-11 %), no del gasto por ticket (ticket medio -2 %). Esta semana nuestro modelo marcó en domicilio 1 alerta de caída. *Hipótesis: como todos los canales se mueven en la misma dirección, el cambio parece general de la provincia (temporada, clima, calendario) y no propio de un canal; con solo 1 restaurante el resultado puede ser casualidad.*

**Caceres.** Domicilio fue el canal que mejor funcionó: +17 % de ventas diarias frente a su media de las 8 semanas anteriores (mediana de 3 restaurantes); autoking -12 %, sala -14 %. Por volumen manda sala (64 % de las ventas). En domicilio, el cambio viene sobre todo del número de tickets (+18 %), no del gasto por ticket (ticket medio -1 %).

**Cadiz.** Ningún canal creció frente a su media de las 8 semanas anteriores; domicilio fue el que menos cayó (-14 %, mediana de 14 restaurantes); autoking -17 %, sala -21 %. Por volumen manda sala (59 % de las ventas). En domicilio, el cambio viene sobre todo del número de tickets (-15 %), no del gasto por ticket (ticket medio -2 %). Esta semana nuestro modelo marcó en domicilio 1 alerta de subida y 1 alerta de caída. *Hipótesis: como todos los canales se mueven en la misma dirección, el cambio parece general de la provincia (temporada, clima, calendario) y no propio de un canal.*

**Cantabria.** Ningún canal creció frente a su media de las 8 semanas anteriores; domicilio fue el que menos cayó (-9 %, mediana de 7 restaurantes); autoking -13 %, sala -31 %. Por volumen manda sala (64 % de las ventas). En domicilio, el cambio viene sobre todo del número de tickets (-9 %), no del gasto por ticket (ticket medio -3 %). *Hipótesis: como todos los canales se mueven en la misma dirección, el cambio parece general de la provincia (temporada, clima, calendario) y no propio de un canal.*

**Castellon.** Ningún canal creció frente a su media de las 8 semanas anteriores; domicilio fue el que menos cayó (-14 %, mediana de 7 restaurantes); autoking -16 %, sala -19 %. La ventaja sobre el segundo es de solo 1.5 puntos: casi un empate. Por volumen manda sala (63 % de las ventas). En domicilio, el cambio viene sobre todo del número de tickets (-13 %), no del gasto por ticket (ticket medio 0 %). *Hipótesis: como todos los canales se mueven en la misma dirección, el cambio parece general de la provincia (temporada, clima, calendario) y no propio de un canal.*

**Ciudad Real.** Autoking fue el canal que mejor funcionó: 0 % de ventas diarias frente a su media de las 8 semanas anteriores (mediana de 4 restaurantes); sala -12 %, domicilio -14 %. Por volumen manda sala (61 % de las ventas). En autoking, el cambio viene sobre todo del número de tickets (+1 %), no del gasto por ticket (ticket medio 0 %).

**Cordoba.** Ningún canal creció frente a su media de las 8 semanas anteriores; autoking fue el que menos cayó (-4 %, mediana de 5 restaurantes); domicilio -4 %, sala -6 %. La ventaja sobre el segundo es de solo 0.6 puntos: casi un empate. Por volumen manda sala (57 % de las ventas). En autoking, el cambio viene sobre todo del número de tickets (+5 %), no del gasto por ticket (ticket medio -3 %).

**Cuenca.** Domicilio fue el canal que mejor funcionó: +38 % de ventas diarias frente a su media de las 8 semanas anteriores (mediana de 1 restaurante); autoking -6 %, sala -15 %. Por volumen manda sala (63 % de las ventas). En domicilio, el cambio viene sobre todo del número de tickets (+35 %), no del gasto por ticket (ticket medio +2 %). Esta semana hubo festivo en la provincia: 21/09 (local). *Hipótesis: el festivo puede haber cambiado el reparto entre canales; con solo 1 restaurante el resultado puede ser casualidad.*

**Girona.** Ningún canal creció frente a su media de las 8 semanas anteriores; autoking fue el que menos cayó (-13 %, mediana de 6 restaurantes); domicilio -14 %, sala -41 %. La ventaja sobre el segundo es de solo 0.5 puntos: casi un empate. Por volumen manda sala (74 % de las ventas). En autoking, el cambio viene sobre todo del número de tickets (-10 %), no del gasto por ticket (ticket medio -6 %). *Hipótesis: como todos los canales se mueven en la misma dirección, el cambio parece general de la provincia (temporada, clima, calendario) y no propio de un canal.*

**Granada.** Ningún canal creció frente a su media de las 8 semanas anteriores; sala fue el que menos cayó (-5 %, mediana de 4 restaurantes); autoking -8 %, domicilio -12 %. En sala, el cambio viene sobre todo del número de tickets (-5 %), no del gasto por ticket (ticket medio -1 %). Esta semana nuestro modelo marcó en sala 3 alertas de subida. *Hipótesis: como todos los canales se mueven en la misma dirección, el cambio parece general de la provincia (temporada, clima, calendario) y no propio de un canal.*

**Guadalajara.** Autoking fue el canal que mejor funcionó: +3 % de ventas diarias frente a su media de las 8 semanas anteriores (mediana de 4 restaurantes); domicilio -1 %, sala -9 %. Por volumen manda sala (60 % de las ventas). En autoking, el cambio viene sobre todo del gasto por ticket (ticket medio +3 %), más que del número de tickets (+1 %).

**Guipuzcoa.** Ningún canal creció frente a su media de las 8 semanas anteriores; autoking fue el que menos cayó (-2 %, mediana de 3 restaurantes); domicilio -5 %, sala -24 %. Por volumen manda sala (67 % de las ventas). En autoking, el cambio viene sobre todo del número de tickets (-2 %), no del gasto por ticket (ticket medio -1 %).

**Huelva.** Ningún canal creció frente a su media de las 8 semanas anteriores; domicilio fue el que menos cayó (-8 %, mediana de 5 restaurantes); autoking -9 %, sala -11 %. La ventaja sobre el segundo es de solo 1.1 puntos: casi un empate. Por volumen manda sala (59 % de las ventas). En domicilio, el cambio viene sobre todo del número de tickets (-5 %), no del gasto por ticket (ticket medio -3 %). Esta semana nuestro modelo marcó en domicilio 1 alerta de caída. *Hipótesis: como todos los canales se mueven en la misma dirección, el cambio parece general de la provincia (temporada, clima, calendario) y no propio de un canal.*

**Jaen.** Ningún canal creció frente a su media de las 8 semanas anteriores; autoking fue el que menos cayó (-5 %, mediana de 2 restaurantes); domicilio -7 %, sala -11 %. La ventaja sobre el segundo es de solo 1.9 puntos: casi un empate. Por volumen manda sala (58 % de las ventas). En autoking, el cambio viene sobre todo del gasto por ticket (ticket medio -7 %), más que del número de tickets (+2 %). *Hipótesis: como todos los canales se mueven en la misma dirección, el cambio parece general de la provincia (temporada, clima, calendario) y no propio de un canal; con solo 2 restaurantes el resultado puede ser casualidad.*

**La Coruna.** Ningún canal creció frente a su media de las 8 semanas anteriores; domicilio fue el que menos cayó (-7 %, mediana de 9 restaurantes); autoking -9 %, sala -16 %. Por volumen manda sala (65 % de las ventas). En domicilio, el cambio viene sobre todo del número de tickets (-4 %), no del gasto por ticket (ticket medio -2 %). *Hipótesis: como todos los canales se mueven en la misma dirección, el cambio parece general de la provincia (temporada, clima, calendario) y no propio de un canal.*

**La Rioja.** Domicilio fue el canal que mejor funcionó: +19 % de ventas diarias frente a su media de las 8 semanas anteriores (mediana de 3 restaurantes); autoking -4 %, sala -19 %. Por volumen manda sala (63 % de las ventas). En domicilio, el cambio viene sobre todo del número de tickets (+22 %), no del gasto por ticket (ticket medio -2 %).

**Las Palmas.** Ningún canal creció frente a su media de las 8 semanas anteriores; domicilio fue el que menos cayó (-9 %, mediana de 8 restaurantes); sala -26 %, autoking -26 %. Por volumen manda sala (76 % de las ventas). En domicilio, el cambio viene sobre todo del número de tickets (-7 %), no del gasto por ticket (ticket medio -4 %). *Hipótesis: como todos los canales se mueven en la misma dirección, el cambio parece general de la provincia (temporada, clima, calendario) y no propio de un canal.*

**Leon.** Domicilio fue el canal que mejor funcionó: +6 % de ventas diarias frente a su media de las 8 semanas anteriores (mediana de 2 restaurantes); autoking -1 %, sala -21 %. Por volumen manda sala (65 % de las ventas). En domicilio, el cambio viene sobre todo del número de tickets (+7 %), no del gasto por ticket (ticket medio 0 %). *Hipótesis: con solo 2 restaurantes el resultado puede ser casualidad.*

**Lleida.** Domicilio fue el canal que mejor funcionó: +4 % de ventas diarias frente a su media de las 8 semanas anteriores (mediana de 1 restaurante); autoking -3 %, sala -12 %. Por volumen manda sala (68 % de las ventas). En domicilio, el cambio viene sobre todo del número de tickets (+6 %), no del gasto por ticket (ticket medio -1 %). *Hipótesis: con solo 1 restaurante el resultado puede ser casualidad.*

**Lugo.** Ningún canal creció frente a su media de las 8 semanas anteriores; autoking fue el que menos cayó (-4 %, mediana de 2 restaurantes); domicilio -5 %, sala -8 %. La ventaja sobre el segundo es de solo 1.4 puntos: casi un empate. Por volumen manda sala (55 % de las ventas). En autoking, el cambio viene sobre todo del gasto por ticket (ticket medio -6 %), más que del número de tickets (+3 %). *Hipótesis: con solo 2 restaurantes el resultado puede ser casualidad.*

**Madrid.** Autoking fue el canal que mejor funcionó: +5 % de ventas diarias frente a su media de las 8 semanas anteriores (mediana de 54 restaurantes); sala +1 %, domicilio 0 %. Por volumen manda sala (61 % de las ventas). En autoking, el cambio viene sobre todo del número de tickets (+8 %), no del gasto por ticket (ticket medio -3 %). Esta semana nuestro modelo marcó en autoking 5 alertas de caída.

**Malaga.** Ningún canal creció frente a su media de las 8 semanas anteriores; autoking fue el que menos cayó (-19 %, mediana de 5 restaurantes); domicilio -21 %, sala -28 %. La ventaja sobre el segundo es de solo 1.7 puntos: casi un empate. Por volumen manda sala (71 % de las ventas). En autoking, el cambio viene sobre todo del número de tickets (-14 %), no del gasto por ticket (ticket medio -6 %). *Hipótesis: como todos los canales se mueven en la misma dirección, el cambio parece general de la provincia (temporada, clima, calendario) y no propio de un canal.*

**Melilla.** Ningún canal creció frente a su media de las 8 semanas anteriores; autoking fue el que menos cayó (-10 %, mediana de 1 restaurante); sala -13 %, domicilio -14 %. Por volumen manda sala (45 % de las ventas). En autoking, el cambio viene sobre todo del gasto por ticket (ticket medio -6 %), más que del número de tickets (-5 %). *Hipótesis: como todos los canales se mueven en la misma dirección, el cambio parece general de la provincia (temporada, clima, calendario) y no propio de un canal; con solo 1 restaurante el resultado puede ser casualidad.*

**Murcia.** Ningún canal creció frente a su media de las 8 semanas anteriores; domicilio fue el que menos cayó (-4 %, mediana de 17 restaurantes); autoking -8 %, sala -11 %. Por volumen manda sala (61 % de las ventas). En domicilio, el cambio viene sobre todo del número de tickets (-9 %), no del gasto por ticket (ticket medio +1 %).

**Navarra.** Autoking fue el canal que mejor funcionó: +6 % de ventas diarias frente a su media de las 8 semanas anteriores (mediana de 1 restaurante); domicilio +1 %, sala -16 %. Por volumen manda sala (56 % de las ventas). En autoking, el cambio viene sobre todo del número de tickets (+11 %), no del gasto por ticket (ticket medio -5 %). *Hipótesis: con solo 1 restaurante el resultado puede ser casualidad.*

**Ourense.** Ningún canal creció frente a su media de las 8 semanas anteriores; domicilio fue el que menos cayó (-2 %, mediana de 2 restaurantes); autoking -12 %, sala -18 %. Por volumen manda sala (61 % de las ventas). En domicilio, el cambio viene sobre todo del número de tickets (-2 %), no del gasto por ticket (ticket medio 0 %). *Hipótesis: con solo 2 restaurantes el resultado puede ser casualidad.*

**Palencia.** Autoking fue el canal que mejor funcionó: +1 % de ventas diarias frente a su media de las 8 semanas anteriores (mediana de 1 restaurante); domicilio -2 %, sala -28 %. Por volumen manda sala (60 % de las ventas). En autoking, el cambio viene sobre todo del gasto por ticket (ticket medio +3 %), más que del número de tickets (-1 %). *Hipótesis: con solo 1 restaurante el resultado puede ser casualidad.*

**Pontevedra.** Ningún canal creció frente a su media de las 8 semanas anteriores; domicilio fue el que menos cayó (-15 %, mediana de 6 restaurantes); sala -21 %, autoking -25 %. Por volumen manda sala (68 % de las ventas). En domicilio, el cambio viene sobre todo del número de tickets (-15 %), no del gasto por ticket (ticket medio -2 %). *Hipótesis: como todos los canales se mueven en la misma dirección, el cambio parece general de la provincia (temporada, clima, calendario) y no propio de un canal.*

**Salamanca.** Domicilio fue el canal que mejor funcionó: +1 % de ventas diarias frente a su media de las 8 semanas anteriores (mediana de 4 restaurantes); autoking 0 %, sala -8 %. La ventaja sobre el segundo es de solo 1.9 puntos: casi un empate. Por volumen manda sala (69 % de las ventas). En domicilio, el cambio viene sobre todo del número de tickets (+4 %), no del gasto por ticket (ticket medio -2 %).

**Segovia.** Domicilio fue el canal que mejor funcionó: +2 % de ventas diarias frente a su media de las 8 semanas anteriores (mediana de 1 restaurante); autoking -6 %, sala -15 %. Por volumen manda sala (72 % de las ventas). En domicilio, el cambio viene sobre todo del gasto por ticket (ticket medio +6 %), más que del número de tickets (-3 %). *Hipótesis: con solo 1 restaurante el resultado puede ser casualidad.*

**Sevilla.** Ningún canal creció frente a su media de las 8 semanas anteriores; domicilio fue el que menos cayó (-1 %, mediana de 20 restaurantes); autoking -1 %, sala -6 %. La ventaja sobre el segundo es de solo 0.2 puntos: casi un empate. Por volumen manda sala (59 % de las ventas). En domicilio, el cambio viene sobre todo del número de tickets (-1 %), no del gasto por ticket (ticket medio -1 %).

**Tarragona.** Ningún canal creció frente a su media de las 8 semanas anteriores; autoking fue el que menos cayó (-18 %, mediana de 5 restaurantes); domicilio -28 %, sala -35 %. Por volumen manda sala (65 % de las ventas). En autoking, el cambio viene sobre todo del número de tickets (-10 %), no del gasto por ticket (ticket medio -8 %). Esta semana hubo festivo en la provincia: 23/09 (local). *Hipótesis: como todos los canales se mueven en la misma dirección, el cambio parece general de la provincia (temporada, clima, calendario) y no propio de un canal; el festivo puede haber cambiado el reparto entre canales.*

**Tenerife.** Ningún canal creció frente a su media de las 8 semanas anteriores; domicilio fue el que menos cayó (-2 %, mediana de 9 restaurantes); autoking -9 %, sala -20 %. Por volumen manda sala (73 % de las ventas). En domicilio, el cambio viene sobre todo del número de tickets (-3 %), no del gasto por ticket (ticket medio -1 %).

**Toledo.** Domicilio fue el canal que mejor funcionó: 0 % de ventas diarias frente a su media de las 8 semanas anteriores (mediana de 7 restaurantes); sala -5 %, autoking -7 %. Por volumen manda sala (64 % de las ventas). En domicilio, el cambio viene sobre todo del número de tickets (+2 %), no del gasto por ticket (ticket medio 0 %).

**Valencia.** Ningún canal creció frente a su media de las 8 semanas anteriores; autoking fue el que menos cayó (-8 %, mediana de 21 restaurantes); sala -11 %, domicilio -14 %. Por volumen manda sala (63 % de las ventas). En autoking, el cambio viene sobre todo del gasto por ticket (ticket medio -5 %), más que del número de tickets (-2 %). *Hipótesis: como todos los canales se mueven en la misma dirección, el cambio parece general de la provincia (temporada, clima, calendario) y no propio de un canal.*

**Valladolid.** Domicilio fue el canal que mejor funcionó: +3 % de ventas diarias frente a su media de las 8 semanas anteriores (mediana de 4 restaurantes); autoking 0 %, sala -10 %. Por volumen manda sala (72 % de las ventas). En domicilio, el cambio viene sobre todo del número de tickets (-1 %), no del gasto por ticket (ticket medio +1 %).

**Vizcaya.** Ningún canal creció frente a su media de las 8 semanas anteriores; autoking fue el que menos cayó (-6 %, mediana de 5 restaurantes); domicilio -11 %, sala -18 %. Por volumen manda sala (66 % de las ventas). En autoking, el cambio viene sobre todo del número de tickets (-4 %), no del gasto por ticket (ticket medio -4 %). *Hipótesis: como todos los canales se mueven en la misma dirección, el cambio parece general de la provincia (temporada, clima, calendario) y no propio de un canal.*

**Zamora.** Domicilio fue el canal que mejor funcionó: +4 % de ventas diarias frente a su media de las 8 semanas anteriores (mediana de 2 restaurantes); autoking -10 %, sala -18 %. Por volumen manda sala (61 % de las ventas). En domicilio, el cambio viene sobre todo del número de tickets (+6 %), no del gasto por ticket (ticket medio -2 %). *Hipótesis: con solo 2 restaurantes el resultado puede ser casualidad.*

**Zaragoza.** Autoking fue el canal que mejor funcionó: +8 % de ventas diarias frente a su media de las 8 semanas anteriores (mediana de 4 restaurantes); domicilio +3 %, sala -11 %. Por volumen manda sala (66 % de las ventas). En autoking, el cambio viene sobre todo del número de tickets (+4 %), no del gasto por ticket (ticket medio +2 %).

## Todo el periodo: semanas que ganó cada canal

| Provincia | Sala | Domicilio | Autoking | Canal que más gana |
|---|---|---|---|---|
| Alava | 53 | 58 | 54 | Domicilio |
| Albacete | 73 | 60 | 32 | Sala |
| Alicante | 63 | 55 | 47 | Sala |
| Almeria | 52 | 70 | 43 | Domicilio |
| Asturias | 61 | 63 | 41 | Domicilio |
| Avila | 70 | 62 | 33 | Sala |
| Badajoz | 52 | 48 | 39 | Sala |
| Baleares | 57 | 56 | 52 | Sala |
| Barcelona | 63 | 58 | 44 | Sala |
| Burgos | 66 | 60 | 39 | Sala |
| Caceres | 50 | 49 | 39 | Sala |
| Cadiz | 62 | 64 | 39 | Domicilio |
| Cantabria | 60 | 61 | 44 | Domicilio |
| Castellon | 63 | 54 | 48 | Sala |
| Ciudad Real | 62 | 55 | 48 | Sala |
| Cordoba | 61 | 59 | 45 | Sala |
| Cuenca | 59 | 65 | 41 | Domicilio |
| Girona | 60 | 64 | 41 | Domicilio |
| Granada | 60 | 75 | 30 | Domicilio |
| Guadalajara | 59 | 53 | 53 | Sala |
| Guipuzcoa | 58 | 53 | 54 | Sala |
| Huelva | 57 | 70 | 38 | Domicilio |
| Jaen | 53 | 61 | 51 | Domicilio |
| La Coruna | 59 | 70 | 36 | Domicilio |
| La Rioja | 54 | 58 | 53 | Domicilio |
| Las Palmas | 58 | 61 | 46 | Domicilio |
| Leon | 62 | 54 | 49 | Sala |
| Lleida | 56 | 61 | 48 | Domicilio |
| Lugo | 60 | 52 | 53 | Sala |
| Madrid | 68 | 66 | 31 | Sala |
| Malaga | 57 | 63 | 45 | Domicilio |
| Melilla | 56 | 71 | 37 | Domicilio |
| Murcia | 61 | 67 | 37 | Domicilio |
| Navarra | 63 | 50 | 52 | Sala |
| Ourense | 65 | 56 | 44 | Sala |
| Palencia | 69 | 53 | 43 | Sala |
| Pontevedra | 58 | 62 | 45 | Domicilio |
| Salamanca | 66 | 64 | 35 | Sala |
| Segovia | 61 | 60 | 44 | Sala |
| Sevilla | 62 | 60 | 43 | Sala |
| Tarragona | 64 | 66 | 35 | Domicilio |
| Tenerife | 51 | 60 | 54 | Domicilio |
| Toledo | 60 | 66 | 39 | Domicilio |
| Valencia | 60 | 64 | 41 | Domicilio |
| Valladolid | 55 | 59 | 51 | Domicilio |
| Vizcaya | 51 | 60 | 54 | Domicilio |
| Zamora | 59 | 60 | 46 | Domicilio |
| Zaragoza | 57 | 60 | 48 | Domicilio |
