/* =============================================================================
   Radar de ventas · versión con datos reales y diseño de la primera maqueta
   De dónde sale cada cosa (todo lo generan los scripts a partir de los CSV reales):
     window.ANOMALIAS    <- datos/anomalias.csv (nuestro modelo)          · pipeline/exportar_datos.py
     window.RESTAURANTES <- datos/entrada/restaurantes.csv           · pipeline/exportar_datos.py
     window.FESTIVOS     <- datos/entrada/calendario.csv               · pipeline/exportar_datos.py
     window.VENTAS       <- datos/entrada/ventas_diarias.csv           · pipeline/exportar_datos.py
     window.INFORME      <- informe semanal                            · pipeline/informe_semanal.py
     window.MAPA         <- contorno de las provincias (mapa.js, fijo)
   La página no inventa cifras: pinta esos datos y hace cuentas sencillas (contar, mediana).
   IA generativa: si la app se abre desde servidor.py (http://localhost:8000), el asistente llama a
     /api/explicar y /api/preguntar con SOLO la alerta seleccionada. Sin servidor o sin clave, usa las
     plantillas de siempre y muestra un aviso.
   ============================================================================= */
(function (A, R, V, M, I, FES) {
  const $ = s => document.querySelector(s);
  if (!Array.isArray(A)) {
    document.body.innerHTML = '<div class="aviso"><h2>Faltan los datos</h2><p>No encuentro <b>datos_reales.js</b>. Genéralo con <code>python pipeline/exportar_datos.py</code>.</p></div>';
    return;
  }
  FES = FES || {};

  // ---------------------------------------------------------------- utilidades
  const DIAS = ['domingo', 'lunes', 'martes', 'miércoles', 'jueves', 'viernes', 'sábado'];
  const MES = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre'];
  const MESC = ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic'];
  const f = iso => new Date(iso + 'T00:00:00Z');
  const sumar = (iso, n) => new Date(f(iso).getTime() + n * 864e5).toISOString().slice(0, 10);
  const difDias = (a, b) => Math.round((f(a) - f(b)) / 864e5);
  const lunes = iso => sumar(iso, -((f(iso).getUTCDay() + 6) % 7));
  const larga = iso => { const d = f(iso); return `${DIAS[d.getUTCDay()]} ${d.getUTCDate()} de ${MES[d.getUTCMonth()]}`; };
  const media = iso => { const d = f(iso); return `${d.getUTCDate()} ${MESC[d.getUTCMonth()]}`; };
  const may = s => s.charAt(0).toUpperCase() + s.slice(1);
  const pct = p => p == null ? '—' : (p < 0 ? '−' : '+') + Math.round(Math.abs(p)) + ' %';
  const miles = n => Math.round(n).toLocaleString('es-ES');
  const esc = s => String(s == null ? '' : s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const CANAL = { sala: 'Sala', autoking: 'AutoKing', domicilio: 'Domicilio' };
  const nCanal = c => CANAL[c] || c;
  const CANAL_FRASE = { sala: 'la sala', autoking: 'el AutoKing', domicilio: 'los pedidos a domicilio' };
  const NIVELES = ['rojo', 'naranja', 'amarillo', 'gris'];
  const COLOR = { rojo: 'var(--rojo)', naranja: 'var(--naranja)', amarillo: 'var(--amarillo)', gris: 'var(--gris)' };
  const UMBRAL = { rojo: 'score > 0,9', naranja: 'score > 0,75', amarillo: 'score > 0,5', gris: 'score ≤ 0,5' };
  const VERDE = { rojo: 'var(--v3)', naranja: 'var(--v2)', amarillo: 'var(--v1)', gris: 'var(--gris)' };
  const col = a => a.tipo === 'subida' ? VERDE[a.nivel] : COLOR[a.nivel];       // color de una alerta
  const cls = a => (a.tipo === 'subida' ? 'v-' : '') + a.nivel;                     // clase css del punto
  const GRADO = { rojo: 'muy fuerte', naranja: 'fuerte', amarillo: 'moderada', gris: 'leve' };
  const etiqueta = a => `${a.tipo === 'caida' ? 'caída' : 'subida'} ${GRADO[a.nivel]}`;
  // la peor alerta de una lista: primero las caídas (por gravedad); si solo hay subidas, la subida más fuerte
  const rango = a => (a.nivel === 'gris' ? 20 : 0) + (a.tipo === 'caida' ? 0 : 10) + NIVELES.indexOf(a.nivel);
  const peorDe = l => l.slice().sort((x, y) => rango(x) - rango(y))[0];
  const palabra = t => t === 'caida' ? 'Caída' : 'Subida';

  // ---------------------------------------------------------------- índices
  A.forEach((a, i) => { a.id = i; if (!a.nivel) a.nivel = a.score > 0.9 ? 'rojo' : a.score > 0.75 ? 'naranja' : a.score > 0.5 ? 'amarillo' : 'gris'; });
  if (!Array.isArray(R)) R = [...new Set(A.map(a => a.restaurante_id))].map(id => ({ restaurante_id: id, provincia: '' }));
  const LOCAL = {}; R.forEach(r => LOCAL[r.restaurante_id] = r);
  // TELÉFONOS REALES: escribidlos aquí, uno por local. Los locales que no estén aquí usan +34 000 000 000, un número DE EJEMPLO que no existe.
  const TELEFONOS = {
    // 'R431': '+34 600 123 456',
  };
  const provDe = id => (LOCAL[id] && LOCAL[id].provincia) || '';
  const nProv = slug => slug ? ((M && M.provincias[slug] && M.provincias[slug].nombre) || may(slug.replace(/-/g, ' '))) : 'Sin provincia';
  const porDia = {}; A.forEach(a => (porDia[a.fecha] = porDia[a.fecha] || []).push(a));
  const porLocal = {}; A.forEach(a => (porLocal[a.restaurante_id] = porLocal[a.restaurante_id] || []).push(a));
  const anomDe = {}; A.forEach(a => anomDe[a.restaurante_id + '|' + a.canal + '|' + a.fecha] = a);
  const fechas = Object.keys(porDia).sort();
  const PRIMERA = fechas[0], ULTIMA = fechas[fechas.length - 1];
  const SEMANAS = []; for (let s = lunes(PRIMERA); s <= ULTIMA; s = sumar(s, 7)) SEMANAS.push(s);
  const PROVS = [...new Set(R.map(r => r.provincia))].sort((a, b) => nProv(a).localeCompare(nProv(b), 'es'));

  // ventas reales y "lo normal" (mismo día de la semana, 4 semanas anteriores, sin días con anomalía).
  // Gemelo de lo_normal() en backend/capa_estadistica.py: si cambias uno, cambia el otro (la web debe funcionar sin servidor).
  const venta = (local, canal, iso) => { const s = V && V.series[local + '|' + canal]; if (!s) return null; const i = difDias(iso, V.inicio); return i >= 0 && i < s.length ? s[i] : null; };
  function normal(local, canal, iso) {
    const vals = [7, 14, 21, 28].map(k => sumar(iso, -k)).filter(d => !anomDe[local + '|' + canal + '|' + d]).map(d => venta(local, canal, d)).filter(v => v != null).sort((a, b) => a - b);
    if (vals.length < 2) return null;
    const m = vals.length % 2 ? vals[(vals.length - 1) / 2] : (vals[vals.length / 2 - 1] + vals[vals.length / 2]) / 2;
    return { min: vals[0], max: vals[vals.length - 1], med: m };
  }
  const festivo = (prov, iso) => (FES[prov] && FES[prov][iso]) || null;

  // ---------------------------------------------------------------- tooltip
  const tip = $('#tip');
  const ponerTip = (html, e) => { tip.innerHTML = html; tip.style.display = 'block'; tip.style.left = Math.min(e.clientX + 14, innerWidth - 310) + 'px'; tip.style.top = (e.clientY + 16) + 'px'; };
  document.addEventListener('mousemove', e => {
    if (tip.dataset.fijo) return;
    const t = e.target.closest && e.target.closest('[data-tip]');
    if (!t) { tip.style.display = 'none'; return; }
    ponerTip(t.dataset.tip, e);
  });

  // ================================================================ LOGIN
  // Usuarios de DEMOSTRACIÓN (no es seguridad real: todos los datos están en este ordenador).
  //   Dirección: usuario "director", contraseña "director"
  //   Gerente:   usuario = código del restaurante (p. ej. R431), contraseña "gerente"
  let usuario = null;
  try { usuario = JSON.parse(sessionStorage.getItem('radar_usuario')); } catch (e) { /* sin almacenamiento */ }
  let rolLogin = 'director';
  const PISTA = { director: 'Demo · usuario <b>director</b> · contraseña <b>director</b>',
    gerente: 'Demo · usuario = código de tu restaurante (p. ej. <b>R431</b>) · contraseña <b>gerente</b>' };
  function pintarLogin() {
    document.querySelectorAll('.rol').forEach(b => b.classList.toggle('on', b.dataset.rol === rolLogin));
    $('#usuario').placeholder = rolLogin === 'director' ? 'director' : 'R431';
    $('#pistaLogin').innerHTML = PISTA[rolLogin];
  }
  $('#roles').addEventListener('click', e => { const b = e.target.closest('.rol'); if (b) { rolLogin = b.dataset.rol; $('#errorLogin').textContent = ''; pintarLogin(); } });
  $('#formLogin').addEventListener('submit', e => {
    e.preventDefault();
    const u = $('#usuario').value.trim(), c = $('#clave').value;
    let ok = null;
    if (rolLogin === 'director' && u.toLowerCase() === 'director' && c === 'director') ok = { rol: 'director' };
    if (rolLogin === 'gerente' && LOCAL[u.toUpperCase()] && c === 'gerente') ok = { rol: 'gerente', local: u.toUpperCase() };
    if (!ok) { $('#errorLogin').textContent = rolLogin === 'gerente' && !LOCAL[u.toUpperCase()] ? 'Ese restaurante no existe.' : 'Usuario o contraseña incorrectos.'; return; }
    usuario = ok;
    try { sessionStorage.setItem('radar_usuario', JSON.stringify(ok)); } catch (err) { /* nada */ }
    arrancar();
  });
  $('#salir').addEventListener('click', () => { try { sessionStorage.removeItem('radar_usuario'); } catch (e) { /* nada */ } location.reload(); });
  const G = () => usuario && usuario.rol === 'gerente';

  // ================================================================ ESTADO
  const guardado = (() => { try { return JSON.parse(localStorage.getItem('radar_feedback') || '{}'); } catch (e) { return {}; } })();
  const est = { vista: 'alertas', semana: null, dia: null, canal: 'todos', nivel: 'amarillo', prov: null, local: null, buscar: '',
    sel: null, limite: 60, minEuros: 0, orden: 'prioridad', abiertas: {}, feedback: guardado, provInf: null, chat: [] };

  function arrancar() {
    $('#login').hidden = true; $('#app').hidden = false;
    $('#quien').textContent = G() ? `Gerente · ${usuario.local}` : 'Dirección';
    if (G()) { est.local = usuario.local; const mias = (porLocal[usuario.local] || []).filter(a => a.nivel !== 'gris').map(a => a.fecha).sort(); est.semana = lunes(mias.length ? mias.pop() : ULTIMA); }
    else est.semana = lunes(sumar(ULTIMA, -6));   // última semana completa
    $('#mapaCard').hidden = G(); $('#izq').classList.toggle('sola', G()); $('#despProv').hidden = G();
    render();
  }

  // ================================================================ DATOS DEL PERIODO
  const enPeriodo = a => est.dia ? a.fecha === est.dia : (a.fecha >= est.semana && a.fecha <= sumar(est.semana, 6));
  const pasa = (a, sin = {}) => enPeriodo(a) &&
    (est.canal === 'todos' || a.canal === est.canal) &&
    (est.nivel === 'todos' || NIVELES.indexOf(a.nivel) <= NIVELES.indexOf(est.nivel)) &&
    (!G() || a.restaurante_id === usuario.local) &&
    (sin.prov || !est.prov || provDe(a.restaurante_id) === est.prov) &&
    (sin.local || !est.local || a.restaurante_id === est.local);
  function periodoA(sin) { const out = []; for (let d = est.dia || est.semana, k = 0; k < (est.dia ? 1 : 7); k++, d = sumar(d, 1)) (porDia[d] || []).forEach(a => pasa(a, sin) && out.push(a)); return out; }

  // Una fila por anomalía (un día, un local, un canal), tal cual viene en anomalias.csv
  function episodios(lista) {
    return lista.map(a => {
      const v = venta(a.restaurante_id, a.canal, a.fecha), nr = normal(a.restaurante_id, a.canal, a.fecha);
      return { id: a.restaurante_id + '|' + a.canal + '|' + a.fecha, local: a.restaurante_id, canal: a.canal, tipo: a.tipo, dias: [a],
        desde: a.fecha, hasta: a.fecha, n: 1, score: a.score, nivel: a.nivel, pct: a.pct,
        euros: v != null && nr ? v - nr.med : null, todoLocal: /resto del local|generalizada/.test(a.explicacion) };
    }).sort((x, y) => (x.tipo === 'caida' ? 0 : 1) - (y.tipo === 'caida' ? 0 : 1) || y.score - x.score || (x.desde < y.desde ? -1 : 1));   // primero las caídas
  }

  // ================================================================ RENDER
  function render() {
    $('#vAlertas').hidden = est.vista !== 'alertas'; $('#vInforme').hidden = est.vista !== 'informe';
    document.querySelectorAll('#vistaTog span').forEach(s => s.classList.toggle('on', s.dataset.v === est.vista));
    document.body.classList.toggle('scroll', est.vista === 'informe');
    pintarLateral();
    $('#sug').hidden = $('#pregunta').hidden = est.vista === 'informe';
    if (est.vista === 'informe') { vistaInforme(); return; }
    const lista = periodoA(), eps = episodios(lista);
    if (!eps.some(e => e.id === est.sel)) est.sel = eps.length ? eps[0].id : null;
    const ep = eps.find(e => e.id === est.sel);
    pintarCabecera(lista, eps);
    pintarTabla(eps);
    pintarGrafico(ep);
    if (!G()) pintarMapaSemana();
    pintarAsistente(ep);
  }
  const cambiar = c => { Object.assign(est, c); render(); };

  // ---------------------------------------------------------------- lateral
  function chips(id, valor, opciones, campo) {
    $(id).innerHTML = opciones.map(([v, t]) => `<span class="chip ${v === valor ? 'on' : ''}" data-v="${v}">${t}</span>`).join('');
    $(id).onclick = e => { const c = e.target.closest('.chip'); if (c) cambiar({ [campo]: c.dataset.v, limite: 60, sel: null }); };
  }
  function pintarLateral() {
    $('#semana').innerHTML = SEMANAS.map(s => `<option value="${s}" ${s === est.semana ? 'selected' : ''}>${f(s).getUTCMonth() === f(sumar(s, 6)).getUTCMonth() ? f(s).getUTCDate() : media(s)} – ${media(sumar(s, 6))} ${String(f(sumar(s, 6)).getUTCFullYear()).slice(2)}</option>`).join('');
    const cuentaDia = d => (porDia[d] || []).filter(a => (!G() || a.restaurante_id === usuario.local) && (est.nivel === 'todos' || NIVELES.indexOf(a.nivel) <= NIVELES.indexOf(est.nivel))).length;
    $('#dias').innerHTML = ['L', 'M', 'X', 'J', 'V', 'S', 'D'].map((l, k) => { const d = sumar(est.semana, k);
      return `<span class="${est.dia === d ? 'on' : ''}" data-d="${d}" data-tip="${esc(may(larga(d)) + ': ' + cuentaDia(d) + ' alertas')}">${l}<b>${f(d).getUTCDate()}</b></span>`; }).join('') +
      `<span class="toda ${est.dia ? '' : 'on'}" data-d="">Toda la semana</span>`;
    chips('#fCanal', est.canal, [['todos', 'Todos'], ['sala', 'Sala'], ['autoking', 'AutoKing'], ['domicilio', 'Domicilio']], 'canal');
    chips('#fNivel', est.nivel, [['rojo', 'Score &gt; 0,9'], ['naranja', '&gt; 0,75'], ['amarillo', '&gt; 0,5'], ['todos', 'Todas']], 'nivel');

    $('#resFiltros').textContent = [est.dia ? may(larga(est.dia)) : 'Toda la semana', est.canal === 'todos' ? 'todos los canales' : nCanal(est.canal), est.nivel === 'todos' ? 'todas' : UMBRAL[est.nivel]].join(' · ');

    // Provincias y locales: cuántas caídas (rojo) y subidas (verde) tiene cada uno con los filtros elegidos
    const lista = periodoA({ prov: true, local: true }), info = {};
    lista.forEach(a => { const o = info[a.restaurante_id] || (info[a.restaurante_id] = { c: 0, s: 0, l: [] }); a.tipo === 'caida' ? o.c++ : o.s++; o.l.push(a); });
    const num = (c, s) => `<span class="cnt">${c ? `<b class="nc">${c}</b>` : '<b class="n0">·</b>'}${s ? `<b class="ns">${s}</b>` : '<b class="n0">·</b>'}</span>`;
    const peso = l => info[l] ? info[l].l.reduce((t, a) => t + (a.tipo === 'caida' ? 10 ** (3 - NIVELES.indexOf(a.nivel)) : 1), 0) : 0;
    const fila = l => `<div class="rs ${est.local === l ? 'on' : ''}" data-l="${l}"><i class="dot ${info[l] ? cls(peorDe(info[l].l)) : 'k'}"></i>${l}${info[l] ? num(info[l].c, info[l].s) : ''}</div>`;
    $('#resProv').textContent = est.local ? `${est.local} · ${nProv(provDe(est.local))}` : est.prov ? nProv(est.prov) : 'Todas';
    if (G()) return;
    const q = est.buscar.trim().toLowerCase(), sinTilde = t => t.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
    const provs = PROVS.map(p => { const todos = R.filter(r => r.provincia === p).map(r => r.restaurante_id);
      const porNombre = !q || sinTilde(nProv(p)).includes(sinTilde(q)), locs = porNombre ? todos : todos.filter(l => l.toLowerCase().includes(q));
      return { p, locs, total: todos.length, porNombre, c: todos.reduce((t, l) => t + (info[l] ? info[l].c : 0), 0), s: todos.reduce((t, l) => t + (info[l] ? info[l].s : 0), 0), peso: todos.reduce((t, l) => t + peso(l), 0) }; })
      .filter(o => o.locs.length).sort((a, b) => b.peso - a.peso || (b.c + b.s) - (a.c + a.s) || b.total - a.total);
    $('#arbol').innerHTML = (q ? '' : `<div class="pv todas ${!est.prov && !est.local ? 'on' : ''}" data-p=""><span>Todas las provincias</span><span class="tot">${R.length} locales</span></div>`) +
      provs.map(o => {
        const abierta = (q && !o.porNombre) || o.p === est.prov || o.locs.includes(est.local);
        const orden = o.locs.slice().sort((a, b) => peso(b) - peso(a) || a.localeCompare(b));
        return `<div class="pv ${est.prov === o.p ? 'on' : ''} ${abierta ? 'ab' : ''}" data-p="${o.p}"><span>${esc(nProv(o.p))}<span class="tot">${o.total} locales</span></span>${num(o.c, o.s)}</div>` +
          (abierta ? orden.slice(0, 60).map(fila).join('') : '');
      }).join('') + (provs.length ? '' : '<div class="calnote">Ninguna provincia ni local coincide.</div>');
  }

  // ---------------------------------------------------------------- cabecera y resumen
  function pintarCabecera(lista, eps) {
    const ini = est.semana, fin = sumar(est.semana, 6);
    $('#titulo').textContent = est.dia ? `Resumen del ${larga(est.dia)}` : 'Resumen de la semana';
    const donde = G() ? `${usuario.local} · ${nProv(provDe(usuario.local))}` : est.local ? `${est.local} · ${nProv(provDe(est.local))}` : est.prov ? nProv(est.prov) : `${R.length} restaurantes vigilados`;
    $('#subtitulo').textContent = `${media(ini)} – ${media(fin)} ${f(fin).getUTCFullYear()} · ${donde}` + (est.nivel !== 'todos' ? ` · alertas con ${UMBRAL[est.nivel]}` : '');
    // Lo que más le importa a dirección: cuántas caídas graves, cuánto se ha dejado de vender y dónde
    const caidas = eps.filter(e => e.tipo === 'caida'), graves = caidas.filter(e => e.nivel === 'rojo').length;
    const perdido = caidas.reduce((t, e) => t + (e.euros < 0 ? e.euros : 0), 0);
    const locsP = new Set(caidas.filter(e => e.euros < 0).map(e => e.local)).size;
    const porCanal = {}; caidas.forEach(e => { if (e.euros < 0) porCanal[e.canal] = (porCanal[e.canal] || 0) + e.euros; });
    const top = Object.entries(porCanal).sort((a, b) => a[1] - b[1])[0];
    const periodo = est.dia ? 'este día' : 'esta semana';
    $('#kpis').innerHTML =
      `<div class="kpi"><i class="franja" style="background:var(--rojo)"></i><b class="info" data-tip="Caídas de anomalias.csv con score &gt; 0,9 en el periodo, con los filtros elegidos. Las subidas no cuentan: vender más no es un problema.">ⓘ</b><div class="t">Caídas graves ${periodo}</div><div class="v" style="color:var(--rojo)">${graves}</div><div class="d">de ${caidas.length} caída${caidas.length === 1 ? '' : 's'} en total</div></div>` +
      `<div class="kpi"><b class="info" data-tip="Suma, en todas las caídas del periodo, de lo vendido menos lo normal (mediana de los mismos días de la semana de las 4 semanas anteriores, ventas_diarias.csv). Ojo: el reto escala las ventas de cada local, así que es una cifra orientativa.">ⓘ</b><div class="t">Ventas perdidas por caídas</div><div class="v">${perdido ? '−' + miles(-perdido) + ' €' : '0 €'}</div><div class="d">frente a lo normal${locsP ? ` · ${locsP} local${locsP === 1 ? '' : 'es'}` : ''}</div></div>`;
  }

  // ---------------------------------------------------------------- tabla
  const euros = n => n == null ? '—' : (n < 0 ? '−' : '+') + miles(Math.abs(n)) + ' €';
  function pintarTabla(eps) {
    // filtros de la tabla (canal, día y provincia son los mismos que los de arriba; diferencia y orden son solo de la tabla)
    $('#tCanal').value = est.canal;
    $('#tDia').innerHTML = '<option value="">Toda la semana</option>' + [0, 1, 2, 3, 4, 5, 6].map(k => { const d = sumar(est.semana, k); return `<option value="${d}" ${est.dia === d ? 'selected' : ''}>${may(DIAS[f(d).getUTCDay()])} ${f(d).getUTCDate()}</option>`; }).join('');
    const provsSem = [...new Set(periodoA({ prov: true, local: true }).map(a => provDe(a.restaurante_id)))].filter(Boolean).sort((a, b) => nProv(a).localeCompare(nProv(b), 'es'));
    if (est.prov && !provsSem.includes(est.prov)) provsSem.unshift(est.prov);
    $('#tProv').innerHTML = '<option value="">Todas</option>' + provsSem.map(p => `<option value="${p}" ${est.prov === p ? 'selected' : ''}>${esc(nProv(p))}</option>`).join('');
    $('#tProv').disabled = G();
    $('#tMin').value = String(est.minEuros); $('#tOrden').value = est.orden;
    let lista = eps.filter(e => !est.minEuros || (e.euros != null && Math.abs(e.euros) >= est.minEuros));
    if (est.orden === 'perdida') lista = lista.slice().sort((a, b) => (a.euros ?? 0) - (b.euros ?? 0));
    else if (est.orden === 'ganancia') lista = lista.slice().sort((a, b) => (b.euros ?? 0) - (a.euros ?? 0));
    else if (est.orden === 'fecha') lista = lista.slice().sort((a, b) => a.desde < b.desde ? -1 : a.desde > b.desde ? 1 : b.score - a.score);
    $('#cuentaTabla').textContent = `· ${lista.length}`;
    const ver = lista.slice(0, est.limite);
    $('#tabla').innerHTML = ver.length ? ver.map(e => {
      const fb = est.feedback[e.id];
      return `<tr data-id="${esc(e.id)}" class="${e.id === est.sel ? 'hl' : ''} ${fb === 'falsa' ? 'falsa' : ''}">
        <td><span class="dot ${cls(e)}"></span><b>${e.local}</b> <small>${esc(nProv(provDe(e.local)))}</small></td>
        <td>${may(DIAS[f(e.desde).getUTCDay()].slice(0, 3))} ${media(e.desde)}</td><td>${nCanal(e.canal)}</td>
        <td style="color:${e.tipo === 'caida' ? 'var(--rojo)' : 'var(--v3)'}"><b>${palabra(e.tipo)}</b> ${pct(e.pct)}</td>
        <td style="font-weight:600">${euros(e.euros)}</td>
        <td>${e.score.toFixed(2)}</td>
        </tr>`;
    }).join('') : `<tr><td colspan="6" class="vacio">No hay alertas con estos filtros. Prueba con otra semana, otra diferencia o con “Todas” en gravedad.</td></tr>`;
    $('#mas').innerHTML = lista.length > est.limite ? `<button id="verMas">Ver más (${est.limite} de ${lista.length})</button>` : '';
  }

  // ---------------------------------------------------------------- gráfica de ventas (tipo bolsa)
  function pintarGrafico(ep) {
    const g = $('#grafico');
    const local = ep ? ep.local : est.local, canal = ep ? ep.canal : (est.canal !== 'todos' ? est.canal : 'sala');
    $('#notaGrafico').innerHTML = '';
    if (!local) { $('#tituloGrafico').textContent = 'Ventas diarias'; g.innerHTML = '<div class="vacio">Elige una alerta o un local para ver sus ventas.</div>'; return; }
    $('#tituloGrafico').textContent = `${local} · ${nCanal(canal)} — ventas diarias`;
    if (!V || !V.series[local + '|' + canal]) { g.innerHTML = '<div class="vacio">No hay ventas de este canal en ventas_diarias.csv (puede que el local no lo tenga).</div>'; return; }
    const fin = sumar(est.semana, 6) > ULTIMA ? ULTIMA : sumar(est.semana, 6), ini = sumar(est.semana, -42), n = difDias(fin, ini) + 1;
    const pts = Array.from({ length: n }, (_, k) => { const d = sumar(ini, k); return { d, v: venta(local, canal, d), nr: normal(local, canal, d), a: anomDe[local + '|' + canal + '|' + d] }; });
    g.innerHTML = ''; const W = Math.max(360, g.clientWidth || 700), H = Math.max(150, Math.min(800, (g.clientHeight || 254) - 4)), L = 48, Rm = 8, T = 18, B = 24;
    const max = Math.max(1, ...pts.map(p => Math.max(p.v || 0, p.nr ? p.nr.max : 0))) * 1.08;
    const x = k => L + (W - L - Rm) * k / (n - 1), y = v => T + (H - T - B) * (1 - v / max);
    let s = `<svg width="${W}" height="${H}">`;
    // franja suave en el día de la alerta elegida
    if (ep) { const k = difDias(ep.desde, ini), w = (W - L - Rm) / (n - 1); if (k >= 0 && k < n) s += `<rect x="${x(k) - w / 2}" y="${T}" width="${w}" height="${H - T - B}" fill="${col(ep)}" opacity=".18"/>`; }
    [0, .5, 1].forEach(t => { const v = max / 1.08 * t; s += `<line class="g" x1="${L}" x2="${W - Rm}" y1="${y(v)}" y2="${y(v)}"/><text x="${L - 6}" y="${y(v) + 4}" text-anchor="end">${v >= 1000 ? (v / 1000).toFixed(v >= 10000 ? 0 : 1).replace('.', ',') + ' mil' : miles(v)}</text>`; });
    // banda de lo normal
    let arriba = [], abajo = [];
    const cerrar = () => { if (arriba.length > 1) s += `<path d="M${arriba.join('L')}L${abajo.reverse().join('L')}Z" fill="var(--band)"/>`; arriba = []; abajo = []; };
    pts.forEach((p, k) => { if (p.nr) { arriba.push(`${x(k).toFixed(1)},${y(p.nr.max).toFixed(1)}`); abajo.push(`${x(k).toFixed(1)},${y(p.nr.min).toFixed(1)}`); } else cerrar(); });
    cerrar();
    const linea = get => { let d = '', on = false; pts.forEach((p, k) => { const v = get(p); if (v == null) { on = false; return; } d += (on ? 'L' : 'M') + x(k).toFixed(1) + ',' + y(v).toFixed(1); on = true; }); return d; };
    s += `<path id="lineaReal" d="${linea(p => p.v)}" fill="none" stroke="var(--ink)" stroke-width="2"/>`;
    const prov = provDe(local);
    // fechas
    pts.forEach((p, k) => { if (difDias(p.d, est.semana) % 7 === 0) s += `<text x="${x(k)}" y="${H - 6}" text-anchor="middle">${media(p.d)}</text>`; });
    // alertas: un punto del color de su gravedad en el día afectado
    pts.forEach((p, k) => { if (!p.a || p.v == null || (p.a.nivel === 'gris' && est.nivel !== 'todos')) return; const sel = ep && ep.dias.includes(p.a);
      s += `<circle cx="${x(k)}" cy="${y(p.v)}" r="${sel ? 6.5 : 4.5}" fill="${col(p.a)}" stroke="#fff" stroke-width="${sel ? 2.5 : 1.5}"/>`; });
    s += `<line id="cursor" y1="${T}" y2="${H - B}" stroke="#B9B0A6" stroke-dasharray="2 3" style="display:none"/><rect id="zonaH" x="${L}" y="0" width="${W - L - Rm}" height="${H}" fill="transparent"/></svg>`;
    g.innerHTML = s;
    const enSem = pts.filter(p => p.a && p.v != null && p.d >= est.semana && !(p.a.nivel === 'gris' && est.nivel !== 'todos'));
    const nc = enSem.filter(p => p.a.tipo === 'caida').length, ns = enSem.length - nc;
    $('#notaGrafico').innerHTML = `Semana elegida: <b>${nc} caída${nc === 1 ? '' : 's'}</b> y <b>${ns} subida${ns === 1 ? '' : 's'}</b> en ${local} · ${nCanal(canal)}.`;
    const lr = g.querySelector('#lineaReal'), largo = Math.ceil(lr.getTotalLength ? lr.getTotalLength() : 0);
    if (largo) { lr.style.setProperty('--l', largo); lr.style.strokeDasharray = largo; lr.classList.add('linea'); }
    const zona = g.querySelector('#zonaH'), cur = g.querySelector('#cursor');
    zona.addEventListener('mousemove', e => {
      const r = zona.getBoundingClientRect(), k = Math.max(0, Math.min(n - 1, Math.round((e.clientX - r.left) / r.width * (n - 1)))), p = pts[k];
      cur.setAttribute('x1', x(k)); cur.setAttribute('x2', x(k)); cur.style.display = ''; zona.style.cursor = p.a ? 'pointer' : 'default';
      tip.dataset.fijo = 1;
      ponerTip(`<b>${may(larga(p.d))}</b><br>Vendido: ${p.v != null ? miles(p.v) + ' €' : 'sin datos'}` +
        (p.nr ? `<br>Lo normal: ${miles(p.nr.min)} – ${miles(p.nr.max)} €` + (p.v != null ? `<br>Diferencia: ${pct((p.v / p.nr.med - 1) * 100)}` : '') : '') +
        (festivo(prov, p.d) ? `<br>📅 ${esc(festivo(prov, p.d))}` : '') +
        (p.a ? `<br><span style="color:#FFD9A6">● ${may(etiqueta(p.a))} (score ${p.a.score.toFixed(2)}): ${esc(p.a.explicacion)}</span>` : ''), e);
    });
    // pulsar un punto de alerta abre el asistente con esa alerta
    zona.addEventListener('click', e => {
      const r = zona.getBoundingClientRect(), p = pts[Math.max(0, Math.min(n - 1, Math.round((e.clientX - r.left) / r.width * (n - 1))))];
      if (p.a) { tip.style.display = 'none'; delete tip.dataset.fijo; abrirAlerta(p.a); }
    });
    zona.addEventListener('mouseleave', () => { cur.style.display = 'none'; tip.style.display = 'none'; delete tip.dataset.fijo; });
  }

  // ---------------------------------------------------------------- mapas
  function pintarMapa(cont, colorDe, tipDe, sel, alPulsar) {
    if (!M) { cont.innerHTML = '<div class="vacio">Falta mapa.js</div>'; return; }
    const ancho = Math.max(200, Math.min(cont.clientWidth || 380, cont.clientHeight ? cont.clientHeight * M.w / M.h : 1e9));
    cont.innerHTML = `<svg viewBox="0 0 ${M.w} ${M.h}" width="${ancho}" height="${ancho * M.h / M.w}">` +
      Object.entries(M.provincias).map(([slug, p]) => `<path class="prov ${slug === sel ? 'on' : ''}" d="${p.d}" fill="${colorDe(slug)}" data-p="${slug}" data-tip="${esc(tipDe(slug))}"/>`).join('') +
      `<rect x="2" y="${M.h * 0.72}" width="${M.w * 0.3}" height="${M.h * 0.27}" fill="none" stroke="#D9D2C9" stroke-dasharray="3 3" rx="6"/></svg>`;
    cont.onclick = e => { const p = e.target.closest('[data-p]'); if (p) alPulsar(p.dataset.p); };
  }
  function pintarMapaSemana() {
    const lista = periodoA({ prov: true, local: true }), pp = {};
    lista.forEach(a => (pp[provDe(a.restaurante_id)] = pp[provDe(a.restaurante_id)] || []).push(a));
    const resumen = l => { const c = l.filter(a => a.tipo === 'caida').length; return `${c} caída${c === 1 ? '' : 's'} · ${l.length - c} subida${l.length - c === 1 ? '' : 's'}`; };
    pintarMapa($('#mapa'), slug => pp[slug] ? col(peorDe(pp[slug])) : 'var(--nada)',
      slug => `<b>${nProv(slug)}</b><br>` + (pp[slug] ? `${pp[slug].length} alertas: ${resumen(pp[slug])}<br>La peor: ${etiqueta(peorDe(pp[slug]))}` : 'Sin alertas'),
      est.prov, slug => cambiar({ prov: est.prov === slug ? null : slug, local: null, sel: null, abiertas: { [slug]: true } }));
    $('#legMapa').innerHTML = '<b>Caídas</b><span><i class="dot rojo"></i>muy fuerte</span><span><i class="dot naranja"></i>fuerte</span><span><i class="dot amarillo"></i>moderada</span><b style="margin-top:6px">Solo subidas</b><span><i class="dot v-rojo"></i>fuerte</span><span><i class="dot v-amarillo"></i>moderada</span>' + (est.prov ? `<a style="margin-top:6px" href="#" id="quitarProv">quitar ${esc(nProv(est.prov))}</a>` : '');
  }


  // ================================================================ ASISTENTE
  function accion(e) {
    if (e.tipo === 'subida') return e.todoLocal
      ? ['algo puntual ha atraído clientes a todo el local: un evento cerca (concierto, partido, feria) que no está en el calendario, o un error al registrar ventas',
         'Preguntar al gerente qué pasó ese día. Si fue un evento, apuntarlo para preverlo y reforzar personal la próxima vez.', ['Gerente del local', 'Marketing de zona']]
      : [`solo se dispara ${CANAL_FRASE[e.canal]}: una promoción local, un pedido grande o un error al registrar`, 'Revisar los tickets de ese día en ese canal.', ['Gerente del local', 'Control de gestión']];
    if (e.todoLocal) return ['el local cerró o abrió tarde, un corte de luz o una avería en caja', 'Llamar hoy al local para confirmar el horario de ese día y si hubo alguna avería.', ['Gerente del local', 'Mantenimiento']];
    return ({
      domicilio: ['el local esté desactivado o con la zona de reparto recortada en alguna app de delivery, o con tiempos de entrega muy altos', 'Revisar si el local aparece activo en todas las apps de reparto y si la tablet de pedidos funciona.', ['Gerente del local', 'Equipo de Delivery']],
      autoking: ['el carril del AutoKing estuvo cerrado un rato, hay obras en el acceso o falló el equipo de pedidos', 'Preguntar al turno si el AutoKing estuvo cerrado y revisar el equipo del carril.', ['Gerente del local', 'Mantenimiento']],
      sala: ['faltó personal, se cerró parte del comedor o fallaron los quioscos de pedido', 'Revisar con el gerente el cuadrante de turnos y el estado de los quioscos.', ['Gerente del local', 'Operaciones']],
    }[e.canal] || ['algo pasó en el local ese día', 'Revisar con el local qué pasó.', ['Gerente del local']]);
  }
  function contacto(e) {
    // Si el local no está en TELEFONOS se usa un número inventado que no existe (en España ningún número empieza por 0)
    const real = TELEFONOS[e.local], tel = real || '+34 000 000 000';
    return `<a class="btn" href="tel:${tel.replace(/[^\d+]/g, '')}" title="${tel}">📞 Teléfono</a>`;
  }



  // Explicación de la alerta seleccionada: siempre 3 secciones (Qué ha pasado · Causa probable · Recomendación),
  // como en la versión con IA (files.zip). Local, canal y fecha ya están en la cabecera: aquí no se repiten
  // y nunca se nombra el local por su código. Si hay respuesta de la IA, se usa; si no, plantilla con los datos.
  function explicar(e, ia) {
    const d0 = e.dias[0], v = venta(e.local, e.canal, d0.fecha), nr = normal(e.local, e.canal, d0.fecha);
    // Con servidor, el texto viene de él: de la IA (origen 'ia') o, si la IA falla, de la plantilla del servidor
    // (origen 'plantilla'), que usa los hechos de backend/capa_estadistica.py. La plantilla de aquí abajo solo se usa
    // sin servidor (doble clic en index.html).
    const conIA = ia && ia.origen === 'ia', delServidor = ia && (ia.origen === 'ia' || ia.origen === 'plantilla');
    const marca = conIA ? '<div class="meta"><span class="badge ia">IA generativa</span></div>' : '';
    if (!delServidor && (IA.estado === 'comprobando' || (IA.estado === 'ok' && !ia))) return avisoIA(ia);   // esperando a la IA
    let pasado, causa, conf, accTxt, detalle, equipos;
    if (delServidor) {
      pasado = esc(ia.descripcion); causa = esc(ia.causa_probable); conf = ia.confianza_causa;
      accTxt = esc(ia.accion_propuesta); detalle = esc(ia.detalle_accion); equipos = (ia.responsables || []).map(esc);
    } else {
      // Qué ha pasado: lo normal → lo real (variación e impacto)
      pasado = v != null && nr
        ? `Lo normal: <b>${miles(nr.min)}–${miles(nr.max)} €</b> → vendió <b>${miles(v)} €</b> (${pct(d0.pct)}, ${e.euros < 0 ? 'pérdida' : 'ganancia'} de ${miles(Math.abs(e.euros))} €).`
        : `${palabra(e.tipo)} ${GRADO[e.nivel]} frente a lo normal (${pct(d0.pct)}).`;
      // Causa probable: festivo, otros canales del local y locales cercanos
      const prov = provDe(e.local), fes = festivo(prov, d0.fecha);
      const otros = ['sala', 'autoking', 'domicilio'].filter(c => c !== e.canal && anomDe[e.local + '|' + c + '|' + d0.fecha]);
      const vecinos = new Set((porDia[d0.fecha] || []).filter(x => x.restaurante_id !== e.local && provDe(x.restaurante_id) === prov && x.canal === e.canal && x.tipo === e.tipo).map(x => x.restaurante_id));
      const zona = vecinos.size >= 3;
      const [sosp, acc, eq] = zona ? ['algo externo que afecta a toda la zona (tiempo, tráfico u obras)', 'Vigilar si se repite y avisar a la dirección de zona si dura más de 2 días.', ['Dirección de zona']] : accion(e);
      const pista = zona ? `${vecinos.size} locales más de ${esc(nProv(prov))} tienen lo mismo` : fes ? `coincide con ${esc(fes)}` : otros.length ? `también cae ${otros.map(nCanal).join(' y ')} ${G() ? 'de tu local' : 'del local'}` : 'sin festivo ni otros locales afectados';
      causa = `${may(pista)} → lo más probable es que ${sosp}. Es una sospecha sin comprobar.`;
      conf = zona || otros.length ? 'media' : 'baja';
      [detalle, equipos] = [acc, eq]; accTxt = '';
    }
    return `${conIA ? marca : avisoIA(ia)}<h4>Qué ha pasado</h4><p>${pasado}</p>
      <h4>Causa probable</h4><p>${causa}${conf ? ` <span class="mut">(confianza ${esc(conf)})</span>` : ''}</p>
      <h4>Recomendación</h4><div class="act">${accTxt ? `<b>${accTxt}.</b> ` : ''}${detalle}<div class="who">${equipos.map(q => `<span>${q}</span>`).join('')}</div></div>`;
  }

  function responder(tipo, e) {
    if (tipo === 'antes') {
      const prev = (porLocal[e.local] || []).filter(a => a.canal === e.canal && a.tipo === e.tipo && a.fecha < e.desde && a.nivel !== 'gris').sort((a, b) => a.fecha < b.fecha ? 1 : -1);
      if (!prev.length) return `No: es la primera vez que vemos algo así en ${nCanal(e.canal)} ${G() ? 'de tu local' : 'de este local'} (todo el histórico de anomalias.csv).`;
      return `Sí, <b>${prev.length} ${prev.length === 1 ? 'vez' : 'veces'}</b> antes en ${nCanal(e.canal)}. Las últimas: ` + prev.slice(0, 4).map(a => `${media(a.fecha)} ${f(a.fecha).getUTCFullYear()} (${pct(a.pct)})`).join(', ') + '. Si coinciden con las mismas fechas cada año, puede ser un evento que falta en el calendario.';
    }
    if (tipo === 'cerca') {
      const prov = provDe(e.local), d = e.desde;
      const locs = R.filter(r => r.provincia === prov && r.restaurante_id !== e.local).map(r => {
        const v = venta(r.restaurante_id, e.canal, d), nr = normal(r.restaurante_id, e.canal, d);
        return v != null && nr ? { l: r.restaurante_id, p: (v / nr.med - 1) * 100 } : null; }).filter(Boolean);
      if (!locs.length) return `No hay otros locales con ${nCanal(e.canal)} en ${nProv(prov)} para comparar.`;
      const med = locs.map(x => x.p).sort((a, b) => a - b)[Math.floor(locs.length / 2)];
      return `${nCanal(e.canal)} el ${larga(d)} frente a lo normal: <b>${G() ? 'tu local' : 'este local'} ${pct(e.dias[0].pct)}</b> según el modelo; los otros ${locs.length} locales de ${esc(nProv(prov))}, <b>${pct(med)}</b> (mediana, ventas_diarias.csv). ` +
        (Math.abs(med) < 15 ? 'La zona va normal: es algo de este local.' : 'La zona entera se mueve: puede ser algo externo.');
    }
    if (tipo === 'datos') {
      return `De dónde sale cada cosa en esta alerta:<br>• <b>La alerta</b> (tipo, score y texto): fila de <b>anomalias.csv</b> → <code>${e.local}, ${e.canal}, ${e.desde}, ${e.tipo}, ${e.dias[0].score}</code><br>` +
        `• <b>El color</b>: ${e.tipo === 'caida' ? 'las caídas van en rojo, naranja o amarillo' : 'las subidas van en verde'} y la intensidad sale del score (${UMBRAL[e.nivel]} → ${GRADO[e.nivel]}).<br>• <b>La línea de la gráfica</b>: ventas reales del día en <b>ventas_diarias.csv</b>.<br>` +
        `• <b>Lo normal</b>: lo que vendió el local en ese canal los mismos días de la semana de las 4 semanas anteriores.<br>• <b>Festivos</b>: <b>calendario.csv</b>.<br>• <b>El texto del asistente</b>: ${IA.estado === 'ok' ? 'IA generativa (servidor.py) a la que solo se le envían los datos de esta alerta; si falla, plantillas con esos mismos datos.' : 'plantillas con esos datos (la IA no está conectada: abre la app con <code>python servidor.py</code>).'}`;
    }
    if (tipo === 'accion') return 'Lo que haría: ' + accion(e)[1];
    return 'Sin la IA conectada solo sé responder a los botones de abajo. ' + textoAviso();
  }
  const clasificar = t => { t = t.toLowerCase(); if (/antes|otra vez|repet|histor/.test(t)) return 'antes'; if (/cerca|compar|zona|vecin|otros/.test(t)) return 'cerca'; if (/dato|sale|fuente|origen|csv/.test(t)) return 'datos'; if (/hago|hacer|acci|qui[eé]n/.test(t)) return 'accion'; return 'otra'; };

  let epActual = null;
  function pintarAsistente(e) {
    epActual = e;
    if (!e) { $('#ctx').innerHTML = '<b>Sin alerta seleccionada</b>'; $('#log').innerHTML = '<div class="msg">No hay alertas con estos filtros. Elige otra semana, otra gravedad u otro local.</div>'; $('#fb').hidden = true; return; }
    $('#fb').hidden = false;
    $('#texto').placeholder = `Pregunta sobre esta alerta (${e.local} · ${nCanal(e.canal)} · ${media(e.desde)})…`;
    $('#ctx').innerHTML = `<div class="ctx-lbl">Estás hablando de esta alerta</div><span class="dot ${cls(e)}"></span><b>${e.local} · ${nCanal(e.canal)}</b> · ${larga(e.desde)} · ${etiqueta(e)}` + (G() ? '' : `<div class="contacto">${contacto(e)}</div>`);
    if (est.chat.idEp !== e.id) est.chat = Object.assign([], { idEp: e.id });
    pedirExplicacion(e);
    $('#log').innerHTML = `<div class="msg">${explicar(e, IA.cache[e.id])}</div>` + est.chat.map(m => `<div class="msg ${m.yo ? 'yo' : ''}">${m.t}</div>`).join('');
    const fb = est.feedback[e.id];
    document.querySelectorAll('#fb button').forEach(b => b.classList.toggle('on', b.dataset.f === fb));
  }
  // Abre el asistente ligado a una alerta concreta (de la tabla o de un punto de la gráfica)
  function abrirAlerta(a) {
    const c = { sel: a.restaurante_id + '|' + a.canal + '|' + a.fecha, semana: lunes(a.fecha), dia: est.dia === a.fecha ? est.dia : null };
    if (est.nivel !== 'todos' && NIVELES.indexOf(a.nivel) > NIVELES.indexOf(est.nivel)) c.nivel = 'todos';
    if (est.canal !== 'todos' && est.canal !== a.canal) c.canal = 'todos';
    cambiar(c); bot(true); $('#texto').focus();
  }
  function preguntar(texto, tipo) {
    if (!epActual) return;
    // Los botones sugeridos se responden con los datos (sin IA). El texto libre va a la IA si está conectada.
    if (tipo || IA.estado !== 'ok') { est.chat.push({ yo: true, t: esc(texto), txt: texto }, { t: responder(tipo || clasificar(texto), epActual) }); }
    else {
      const e = epActual, historial = est.chat.filter(m => m.txt).map(m => ({ rol: m.yo ? 'usuario' : 'asistente', texto: m.txt }));
      const resp = { t: '<span class="cargando">Pensando…</span>' }, chat = est.chat;
      chat.push({ yo: true, t: esc(texto), txt: texto }, resp);
      llamarIA('api/preguntar', Object.assign(cuerpoIA(e), { pregunta: texto, historial }))
        .then(j => { resp.t = `${esc(j.respuesta)} <span class="badge ia">IA</span>`; resp.txt = j.respuesta; })
        .catch(err => { resp.t = `<span class="meta err">No pude contestar con la IA (${esc(err.message)}).</span> ` + responder(clasificar(texto), e); })
        .then(() => { if (est.chat === chat && epActual) { pintarAsistente(epActual); $('#log').scrollTop = 1e9; } });
    }
    pintarAsistente(epActual); $('#log').scrollTop = 1e9;
  }

  // ================================================================ IA GENERATIVA (servidor.py)
  // Solo funciona si la página se sirve con "python servidor.py" (http://localhost:8000).
  // Con doble clic en index.html (file://) no hay servidor: se usan las plantillas y se avisa.
  const IA = { estado: /^https?:$/.test(location.protocol) ? 'comprobando' : 'sin_servidor', cache: {}, pendiente: {} };
  function textoAviso() {
    return IA.estado === 'sin_clave' ? 'El servidor no encuentra la clave de la IA: define <code>ANTHROPIC_API_KEY</code> (o un archivo <code>.env</code>) y reinicia <code>python servidor.py</code>.'
      : 'Para usar la IA, abre la app con <code>python servidor.py</code> y entra en <b>http://localhost:8000</b> (con doble clic en index.html no hay IA).';
  }
  function avisoIA(ia) {
    if (IA.estado === 'comprobando' || (IA.estado === 'ok' && !ia)) return '<span class="cargando">Analizando la alerta con IA…</span>';
    if (IA.estado !== 'ok') return `<div class="meta"><span class="badge warn">Sin IA</span> ${textoAviso()}</div>`;
    if (ia.origen !== 'ia') return `<div class="meta"><span class="badge warn">Sin IA</span> La IA no respondió y se muestra la explicación con plantillas.${ia.error_ia ? ` <span class="err">(${esc(String(ia.error_ia).slice(0, 160))})</span>` : ''}</div>`;
    return '';
  }
  function llamarIA(ruta, cuerpo) {
    return fetch(ruta, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(cuerpo) })
      .then(r => r.json().catch(() => ({})).then(j => { if (!r.ok) throw new Error(j.error || 'HTTP ' + r.status); return j; }));
  }
  // Lo único que se envía a la IA: la alerta seleccionada y sus datos reales (lo mismo que se ve en pantalla)
  function datosAlerta(e) {
    const d0 = e.dias[0], prov = provDe(e.local), v = venta(e.local, e.canal, d0.fecha), nr = normal(e.local, e.canal, d0.fecha);
    const otros = ['sala', 'autoking', 'domicilio'].filter(c => c !== e.canal && anomDe[e.local + '|' + c + '|' + d0.fecha]);
    const vecinos = [...new Set((porDia[d0.fecha] || []).filter(x => x.restaurante_id !== e.local && provDe(x.restaurante_id) === prov && x.canal === e.canal && x.tipo === e.tipo).map(x => x.restaurante_id))];
    const r = n => n == null ? null : Math.round(n);
    return {
      restaurante: e.local, provincia: nProv(prov), canal: nCanal(e.canal), fecha: d0.fecha, dia_semana: DIAS[f(d0.fecha).getUTCDay()],
      tipo: e.tipo === 'caida' ? 'caída' : 'subida', score: e.score, gravedad: GRADO[e.nivel], color_alerta: e.nivel,
      variacion_pct: d0.pct == null ? null : Math.round(d0.pct), ventas_reales_eur: r(v),
      lo_normal_eur: nr ? { minimo: r(nr.min), mediana: r(nr.med), maximo: r(nr.max), como_se_calcula: 'mismo día de la semana de las 4 semanas anteriores' } : null,
      diferencia_eur: r(e.euros), festivo: festivo(prov, d0.fecha) || 'ninguno',
      afecta_a: vecinos.length >= 3 ? 'toda la zona' : e.todoLocal ? 'todo el local' : 'solo este canal',
      otros_canales_con_alerta_ese_dia: otros.map(nCanal), locales_cercanos_con_la_misma_alerta: vecinos,
      explicacion_modelo: d0.explicacion, nota: 'Las ventas del reto vienen escaladas por local: compara dentro del local, no entre locales.',
    };
  }
  const cuerpoIA = e => ({ restaurante_id: e.local, canal: e.canal, tipo: e.tipo, fechas: [e.desde], modo: G() ? 'gerente' : 'direccion', alerta_interfaz: datosAlerta(e) });
  function pedirExplicacion(e) {
    if (IA.estado !== 'ok' || IA.cache[e.id] || IA.pendiente[e.id]) return;
    IA.pendiente[e.id] = true;
    llamarIA('api/explicar', cuerpoIA(e))
      .then(j => { IA.cache[e.id] = j; })
      .catch(err => { IA.cache[e.id] = { origen: 'error', error_ia: err.message }; })
      .then(() => { delete IA.pendiente[e.id]; if (epActual && epActual.id === e.id) pintarAsistente(epActual); });
  }
  if (IA.estado === 'comprobando') fetch('api/estado').then(r => r.json()).then(j => { IA.estado = j.clave_encontrada ? 'ok' : 'sin_clave'; })
    .catch(() => { IA.estado = 'sin_servidor'; }).then(() => { if (epActual) pintarAsistente(epActual); });

  // ================================================================ INFORME SEMANAL (resumido)
  const slugInf = nombre => nombre.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/ /g, '-');
  const INF = I && I.semanas ? I.semanas.filas.map(fl => Object.fromEntries(I.semanas.columnas.map((c, k) => [c, fl[k]]))) : [];
  INF.forEach(r => r.slug = slugInf(r.provincia));
  const COLCANAL = { sala: 'var(--sala)', domicilio: 'var(--domicilio)', autoking: 'var(--autoking)' };
  const chipC = c => c ? `<span class="canal c-${c}">${nCanal(c)}</span>` : '—';
  const primeraFrase = t => (t || '').split(/(?<=\.)\s/)[0];
  const tarjeta = (t, v, p, color, tipTxt) => `<div class="kpi"><i class="franja" style="background:${color || 'var(--line)'}"></i>${tipTxt ? `<b class="info" data-tip="${esc(tipTxt)}">ⓘ</b>` : ''}<div class="t">${t}</div><div class="v" style="font-size:22px">${v}</div><div class="d">${p}</div></div>`;
  function barras3(r) {
    return '<div class="barras3">' + ['sala', 'domicilio', 'autoking'].map(c => {
      const v = r['var_' + c + '_pct'];
      if (v == null) return `<div class="f"><span>${nCanal(c)}</span><div class="pista2"><i class="cero"></i></div><span class="mut">s/d</span></div>`;
      const w = Math.min(50, Math.abs(v) / 30 * 50);
      return `<div class="f"><span>${nCanal(c)}</span><div class="pista2"><i class="cero"></i><i style="${v >= 0 ? 'left:50%' : 'right:50%'};width:${w}%;background:${COLCANAL[c]}"></i></div><b class="${v >= 0 ? 'pos' : 'neg'}">${pct(v)}</b></div>`;
    }).join('') + '</div>';
  }
  function vistaInforme() {
    $('#titulo').textContent = 'Informe semanal';
    $('#subtitulo').textContent = `${media(est.semana)} – ${media(sumar(est.semana, 6))} ${f(sumar(est.semana, 6)).getUTCFullYear()} · cada canal frente a su propia media de las 8 semanas anteriores`;
    const filas = INF.filter(r => r.semana_inicio === est.semana && r.canal_mejor);
    if (!INF.length) { $('#tarjetas').innerHTML = '<div class="vacio">Falta informe_datos.js (python pipeline/informe_semanal.py).</div>'; return; }
    if (!filas.length) { $('#tarjetas').innerHTML = '<div class="vacio" style="grid-column:1/-1">Esta semana no se puede comparar (está incompleta o no tiene 8 semanas de historia). Elige otra semana a la izquierda.</div>'; $('#mapaInf').innerHTML = ''; $('#infLado').innerHTML = ''; return; }
    const fuente = 'Calculado por pipeline/informe_semanal.py con ventas_diarias.csv, calendario.csv y anomalias.csv.';
    const porSlug = {}; filas.forEach(r => porSlug[r.slug] = r);
    if (G()) {
      const r = porSlug[provDe(usuario.local)]; est.provInf = provDe(usuario.local);
      $('#tarjetas').innerHTML = r ? tarjeta('Canal que mejor funcionó en ' + esc(nProv(r.slug)), `${chipC(r.canal_mejor)} ${pct(r.var_mejor_pct)}`, 'frente a su media de las 8 semanas anteriores', COLCANAL[r.canal_mejor], fuente) +
        tarjeta('Canal que más vende', chipC(r.canal_mas_ventas), `${Math.round(r.cuota_canal_mas_ventas_pct)} % de las ventas de la provincia`, 'var(--line)', fuente) +
        tarjeta('Alertas en la provincia', r.alertas_total, r.festivos ? 'Festivos: ' + esc(r.festivos) : 'Sin festivos esta semana', 'var(--naranja)', fuente) +
        tarjeta('Restaurantes comparados', r.restaurantes, r.muestra_pequena ? '⚠️ pocos locales: tomar con cuidado' : 'en la provincia', 'var(--line)', fuente)
        : '<div class="vacio">Sin datos comparables de tu provincia esta semana.</div>';
    } else {
      const gana = {}; filas.forEach(r => gana[r.canal_mejor] = (gana[r.canal_mejor] || 0) + 1);
      const cg = Object.entries(gana).sort((a, b) => b[1] - a[1])[0];
      const fiables = filas.filter(r => !r.muestra_pequena);
      const mejor = fiables.slice().sort((a, b) => b.var_mejor_pct - a.var_mejor_pct)[0];
      const mediaC = r => { const v = [r.var_sala_pct, r.var_domicilio_pct, r.var_autoking_pct].filter(x => x != null); return v.length ? v.reduce((s, x) => s + x, 0) / v.length : null; };
      const peor = fiables.filter(r => mediaC(r) != null).sort((a, b) => mediaC(a) - mediaC(b))[0];
      const todas = INF.filter(r => r.semana_inicio === est.semana), alertas = todas.reduce((s, r) => s + (r.alertas_total || 0), 0);
      const masAl = todas.slice().sort((a, b) => b.alertas_total - a.alertas_total)[0];
      $('#tarjetas').innerHTML =
        tarjeta('Canal que más crece', cg ? chipC(cg[0]) : '—', cg ? `Es el que mejor va en <b>${cg[1]} de ${filas.length}</b> provincias` : '', cg && COLCANAL[cg[0]], fuente) +
        tarjeta('Mejor provincia', mejor ? esc(nProv(mejor.slug)) : '—', mejor ? `${chipC(mejor.canal_mejor)} <b class="pos">${pct(mejor.var_mejor_pct)}</b> sobre su media` : '', 'var(--ok)', fuente) +
        tarjeta('Provincia que más cae', peor ? esc(nProv(peor.slug)) : '—', peor ? `sus canales caen de media <b class="neg">${pct(mediaC(peor))}</b>` : '', 'var(--rojo)', fuente) +
        tarjeta('Alertas de la semana', alertas, masAl ? `la que más: <b>${esc(nProv(masAl.slug))}</b> (${masAl.alertas_total})` : '', 'var(--naranja)', 'Alertas de anomalias.csv de esa semana (todas las gravedades).');
    }
    pintarMapa($('#mapaInf'), slug => porSlug[slug] ? COLCANAL[porSlug[slug].canal_mejor] : 'var(--nada)',
      slug => { const r = porSlug[slug]; return `<b>${nProv(slug)}</b><br>` + (r ? `Gana ${nCanal(r.canal_mejor)} ${pct(r.var_mejor_pct)}` : 'Sin datos comparables'); },
      est.provInf, slug => cambiar({ provInf: est.provInf === slug ? null : slug }));
    $('#legInf').innerHTML = ['sala', 'domicilio', 'autoking'].map(c => `<span><i class="dot" style="background:${COLCANAL[c]}"></i>${nCanal(c)}</span>`).join('') + '<span><i class="dot" style="background:var(--nada)"></i>Sin datos</span>';
    const r = est.provInf && porSlug[est.provInf];
    $('#infLado').innerHTML = r ? `<div class="ch"><h2>${esc(nProv(r.slug))}</h2><span class="nota">${r.restaurantes} locales</span></div>${barras3(r)}<p style="margin:12px 0 0">${esc(primeraFrase(r.explicacion))}</p>` +
      (r.hipotesis ? `<p class="mut" style="margin:8px 0 0;font-size:12px">${esc(r.hipotesis)}</p>` : '') + `<div class="fuente" style="margin-top:10px">${fuente}</div>`
      : `<div class="ch"><h2>Pulsa una provincia</h2></div><p class="mut">Verás cómo le fue a cada canal frente a su propia media de las 8 semanas anteriores, explicado en una frase.</p><p class="mut" style="font-size:12px">Se comparan porcentajes y no euros, porque el reto escala las ventas de cada restaurante.</p>`;
    pintarAsistenteInforme(r);
  }
  function pintarAsistenteInforme(r) {
    $('#fb').hidden = true; epActual = null;
    $('#ctx').innerHTML = '<b>Informe semanal</b>';
    $('#log').innerHTML = `<div class="msg"><h4>Cómo se lee</h4><p>Para cada provincia comparamos lo que vendió cada canal esta semana con <b>su propia media de las 8 semanas anteriores</b>. El canal que más sube (o menos cae) es el que <b>mejor funcionó</b>.</p>
      <h4>Por qué porcentajes</h4><p>El reto multiplica las ventas de cada restaurante por un número distinto, así que los euros no se pueden sumar entre locales; los porcentajes sí.</p>
      ${r ? `<h4>${esc(nProv(r.slug))}</h4><p>${esc(r.explicacion)}</p>` : ''}</div>`;
  }


  // ================================================================ EVENTOS
  $('#semana').addEventListener('change', e => cambiar({ semana: e.target.value, dia: null, sel: null, limite: 60 }));
  $('#semAnt').addEventListener('click', () => { const k = SEMANAS.indexOf(est.semana); if (k > 0) cambiar({ semana: SEMANAS[k - 1], dia: null, sel: null }); });
  $('#semSig').addEventListener('click', () => { const k = SEMANAS.indexOf(est.semana); if (k < SEMANAS.length - 1) cambiar({ semana: SEMANAS[k + 1], dia: null, sel: null }); });
  $('#dias').addEventListener('click', e => { const s = e.target.closest('[data-d]'); if (s) cambiar({ dia: s.dataset.d || null, sel: null }); });
  $('#buscar').addEventListener('input', e => { est.buscar = e.target.value; pintarLateral(); });
  $('#arbol').addEventListener('click', e => {
    const p = e.target.closest('.pv'), l = e.target.closest('.rs');
    if (l) { cambiar({ local: est.local === l.dataset.l ? null : l.dataset.l, prov: provDe(l.dataset.l), sel: null }); $('#despProv').open = false; }
    else if (p) { const v = p.dataset.p || null; cambiar({ prov: est.prov === v ? null : v, local: null, sel: null }); if (!v) $('#despProv').open = false; }
  });
  // los desplegables se cierran al pulsar fuera
  document.addEventListener('click', e => document.querySelectorAll('details.desp[open]').forEach(d => { if (!d.contains(e.target)) d.open = false; }));
  const bot = abrir => document.body.classList.toggle('botOn', abrir);
  $('#btnBot').addEventListener('click', () => bot(!document.body.classList.contains('botOn')));
  $('#cerrarBot').addEventListener('click', () => bot(false));
  $('#burbuja').addEventListener('click', () => bot(true));
  $('#velo').addEventListener('click', () => bot(false));
  addEventListener('keydown', e => { if (e.key === 'Escape') bot(false); });
  $('#mapaCard').addEventListener('click', e => { if (e.target.id === 'quitarProv') { e.preventDefault(); cambiar({ prov: null, sel: null }); } });
  $('#tabla').addEventListener('click', e => { const tr = e.target.closest('tr[data-id]'); if (!tr) return; cambiar({ sel: tr.dataset.id }); bot(true); $('#texto').focus(); });
  $('#mas').addEventListener('click', e => { if (e.target.id === 'verMas') cambiar({ limite: est.limite + 60 }); });
  $('#tCanal').addEventListener('change', e => cambiar({ canal: e.target.value, sel: null, limite: 60 }));
  $('#tDia').addEventListener('change', e => cambiar({ dia: e.target.value || null, sel: null, limite: 60 }));
  $('#tProv').addEventListener('change', e => cambiar({ prov: e.target.value || null, local: null, sel: null, limite: 60 }));
  $('#tMin').addEventListener('change', e => cambiar({ minEuros: +e.target.value, limite: 60 }));
  $('#tOrden').addEventListener('change', e => cambiar({ orden: e.target.value, limite: 60 }));
  $('#vistaTog').addEventListener('click', e => { const s = e.target.closest('[data-v]'); if (s) cambiar({ vista: s.dataset.v }); });
  $('#fb').addEventListener('click', e => {
    const b = e.target.closest('button'); if (!b || !epActual) return;
    est.feedback[epActual.id] = est.feedback[epActual.id] === b.dataset.f ? undefined : b.dataset.f;
    try { localStorage.setItem('radar_feedback', JSON.stringify(est.feedback)); } catch (err) { /* nada */ }
    render();
  });
  $('#sug').addEventListener('click', e => { const s = e.target.closest('[data-q]'); if (s) preguntar(s.textContent, s.dataset.q); });
  $('#pregunta').addEventListener('submit', e => { e.preventDefault(); const t = $('#texto').value.trim(); if (t) { preguntar(t); $('#texto').value = ''; } });
  let t; addEventListener('resize', () => { clearTimeout(t); t = setTimeout(() => usuario && render(), 200); });

  // ================================================================ INICIO
  if (usuario) arrancar(); else { $('#login').hidden = false; pintarLogin(); }
})(window.ANOMALIAS, window.RESTAURANTES, window.VENTAS, window.MAPA, window.INFORME, window.FESTIVOS);
