/* =====================================================================
   lib/logic.js — RutaLogic
   Lógica pura (sin DOM ni red): validación de hora, tiempo disponible,
   orden de selección, esEstacion, formato y geometría de la ruta.
   Al portar a TypeScript: convertir a `export const RutaLogic = {...}`
   (o funciones exportadas sueltas) y tipar con los tipos del README.
   ===================================================================== */
(function (root) {
  'use strict';

  var RutaLogic = {
    /* ---------- Constantes del dominio ---------- */
    ZONAS: ['Main Street U.S.A.', 'Frontierland', 'Adventureland', 'Fantasyland', 'Discoveryland'],
    /** Duración fija por atracción en el modelo (route_*.json: duracion_min = 3). */
    DURACION_MIN: 3,
    /** Encuadre del mapa: coordenadas x,y de park.json están normalizadas a este viewBox. */
    MAPA_W: 737,
    MAPA_H: 757,
    /** Tiempos de animación de la ruta (segundos). */
    ANIM: { inicio: 0.15, tramo: 0.9, pulsoPorTramo: 1.1, minCalculo: 1.2 },

    DIAS: ['Dom', 'Lun', 'Mar', 'Mié', 'Jue', 'Vie', 'Sáb'],
    DIAS_LARGO: ['domingo', 'lunes', 'martes', 'miércoles', 'jueves', 'viernes', 'sábado'],
    MESES: ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic'],
    MESES_LARGO: ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre'],

    /* ---------- Horas y duraciones ---------- */
    /** "09:30" -> 570 (min desde 00:00); null si no es una hora válida. */
    toMin: function (hhmm) {
      var m = /^(\d{1,2}):(\d{2})/.exec(hhmm || '');
      if (!m) return null;
      var h = +m[1], mi = +m[2];
      if (h > 23 || mi > 59) return null;
      return h * 60 + mi;
    },
    /** 826 -> "13:46" */
    fmtHora: function (min) {
      var t = ((min % 1440) + 1440) % 1440;
      var h = Math.floor(t / 60), m = t % 60;
      return (h < 10 ? '0' : '') + h + ':' + (m < 10 ? '0' : '') + m;
    },
    /** 750 -> "12 h 30 min" · 120 -> "2 h" · 45 -> "45 min" */
    fmtDuracion: function (min) {
      var h = Math.floor(min / 60), m = min % 60;
      if (h && m) return h + ' h ' + m + ' min';
      if (h) return h + ' h';
      return m + ' min';
    },
    plural: function (n, uno, varios) { return n + ' ' + (n === 1 ? uno : varios); },

    /* ---------- Fechas ---------- */
    partesFecha: function (iso) {
      var p = iso.split('-');
      var d = new Date(Date.UTC(+p[0], +p[1] - 1, +p[2]));
      return { dow: d.getUTCDay(), dia: +p[2], mes: +p[1] - 1 };
    },
    /** "2026-11-01" -> "Dom 1 nov" */
    fechaCorta: function (iso) {
      var x = RutaLogic.partesFecha(iso);
      return RutaLogic.DIAS[x.dow] + ' ' + x.dia + ' ' + RutaLogic.MESES[x.mes];
    },
    /** "2026-11-01" -> "domingo 1 de noviembre" */
    fechaLarga: function (iso) {
      var x = RutaLogic.partesFecha(iso);
      return RutaLogic.DIAS_LARGO[x.dow] + ' ' + x.dia + ' de ' + RutaLogic.MESES_LARGO[x.mes];
    },
    horario: function (f) { return f.apertura + '–' + f.cierre; },
    buscarFecha: function (park, iso) {
      return park ? park.fechas.filter(function (f) { return f.fecha === iso; })[0] || null : null;
    },

    /* ---------- Validación de hora y tiempo disponible (§4.2) ---------- */
    /** hora ∈ [apertura, cierre). Devuelve { ok, mensaje, disponibleMin }. */
    validarHora: function (hora, f) {
      if (!f) return { ok: false, mensaje: '', disponibleMin: null };
      var t = RutaLogic.toMin(hora);
      if (t === null) return { ok: false, mensaje: 'Ingresa una hora de inicio.', disponibleMin: null };
      var a = RutaLogic.toMin(f.apertura), c = RutaLogic.toMin(f.cierre);
      if (t < a || t >= c) {
        return { ok: false, mensaje: 'La hora de inicio no es compatible con el horario del parque (' + RutaLogic.horario(f) + ').', disponibleMin: null };
      }
      return { ok: true, mensaje: '', disponibleMin: c - t };
    },

    /* ---------- Nodos ---------- */
    /** Espera del día en minutos, o null si no hay registro. */
    espera: function (nodo, fecha) {
      if (nodo.sin_dato_espera) return null;
      var e = nodo.esperas || {};
      return Object.prototype.hasOwnProperty.call(e, fecha) ? e[fecha] : null;
    },
    /** ÚNICO punto que decide si un nodo es estación de tren.
        Hoy: heurística por nombre. Cuando la API exponga nodo.tipo, se usa ese campo. */
    esEstacion: function (nodo) {
      if (nodo.tipo) return nodo.tipo === 'estacion';
      return /railroad/i.test(nodo.nombre);
    },
    entrada: function (park) {
      return park ? park.nodos.filter(function (n) { return n.es_entrada; })[0] || null : null;
    },
    indice: function (park) {
      var m = {};
      if (park) park.nodos.forEach(function (n) { m[n.id] = n; });
      return m;
    },
    /** Agrupa los nodos seleccionables (sin la entrada) por zona, en el orden de ZONAS. */
    agrupar: function (park) {
      return RutaLogic.ZONAS.map(function (z) {
        return {
          nombre: z,
          nodos: park.nodos
            .filter(function (n) { return n.zona === z && !n.es_entrada; })
            .sort(function (a, b) { return a.nombre.localeCompare(b.nombre, 'es'); })
        };
      });
    },

    /* ---------- Orden de selección ---------- */
    /** Marca al final o desmarca (renumera implícitamente: el orden es el índice + 1). */
    toggleSeleccion: function (sel, id) {
      return sel.indexOf(id) >= 0 ? sel.filter(function (x) { return x !== id; }) : sel.concat([id]);
    },
    quitar: function (sel, id) { return sel.filter(function (x) { return x !== id; }); },
    mismoConjunto: function (a, b) {
      if (!a || !b || a.length !== b.length) return false;
      var s = {};
      a.forEach(function (x) { s[x] = 1; });
      return b.every(function (x) { return s[x] === 1; });
    },
    mismaSeleccion: function (a, b) {
      return !!a && !!b && a.length === b.length && a.every(function (x, i) { return x === b[i]; });
    },
    construirSolicitud: function (fecha, hora, seleccion) {
      return { fecha: fecha, hora_inicio: hora, seleccion: seleccion.slice() };
    },

    /* ---------- Resultado (§4.5) ---------- */
    /** Hora de salida desde la entrada: llegada del 1.er tramo − espera − caminata. */
    horaSalida: function (resultado, solicitud) {
      var it = resultado && resultado.itinerario;
      if (it && it.length) {
        var p = it[0];
        return RutaLogic.fmtHora(RutaLogic.toMin(p.llegada) - p.espera_min - p.caminata_min);
      }
      return solicitud ? solicitud.hora_inicio : '';
    },
    /** Término estimado = llegada de la última parada + su duración. */
    terminoEstimado: function (resultado) {
      var it = resultado && resultado.itinerario;
      if (!it || !it.length) return null;
      var u = it[it.length - 1];
      return RutaLogic.fmtHora(RutaLogic.toMin(u.llegada) + u.duracion_min);
    },
    /** "8 atracciones · 226 de 720 min · término estimado 13:46" */
    resumen: function (resultado) {
      var n = resultado.itinerario.length;
      var t = RutaLogic.terminoEstimado(resultado);
      return RutaLogic.plural(n, 'atracción', 'atracciones') + ' · ' + resultado.tiempo_total_min + ' de ' + resultado.t_max_min + ' min' +
        (t ? ' · término estimado ' + t : '');
    },
    /** "6 atracciones superan el tiempo máximo: A, B, C. Quita otras o cambia la hora de inicio." */
    avisoDescartadas: function (descartadas) {
      var n = descartadas.length;
      if (!n) return '';
      var nombres = descartadas.map(function (d) { return d.nombre; }).join(', ');
      return (n === 1 ? '1 atracción supera' : n + ' atracciones superan') + ' el tiempo máximo: ' + nombres + '. Quita otras o cambia la hora de inicio.';
    },
    /** id -> { orden, ...item } para las paradas del itinerario. */
    paradas: function (resultado) {
      var m = {};
      (resultado && resultado.itinerario || []).forEach(function (it) { m[it.id] = it; });
      return m;
    },
    descartadasIds: function (resultado) {
      var m = {};
      (resultado && resultado.descartadas || []).forEach(function (d) { m[d.id] = true; });
      return m;
    },

    /* ---------- Geometría del mapa ---------- */
    pct: function (v) { return (v * 100).toFixed(3) + '%'; },
    /** Distancia al vecino más cercano, como fracción del ANCHO del mapa (para que las
        áreas de clic, de diámetro ≤ esa distancia, nunca se superpongan). */
    distanciasMinimas: function (nodos) {
      var k = RutaLogic.MAPA_H / RutaLogic.MAPA_W, out = {};
      nodos.forEach(function (a) {
        var best = Infinity;
        nodos.forEach(function (b) {
          if (a === b) return;
          var d = Math.hypot(a.x - b.x, (a.y - b.y) * k);
          if (d < best) best = d;
        });
        out[a.id] = best;
      });
      return out;
    },
    /** Ubicación de la tarjeta flotante según la posición relativa (0..1). */
    tipCls: function (x, y) {
      var c = 'ro-tip';
      if (y < 0.22) c += ' ro-tip--below';
      if (x < 0.2) c += ' ro-tip--l';
      else if (x > 0.8) c += ' ro-tip--r';
      return c;
    },
    /** Flechas rectas entre nodos consecutivos según `tramos` (§4.5).
        Coordenadas en el viewBox 737×757; la flecha empieza fuera del nodo origen y
        termina (con el chevrón) separada del nodo destino. */
    geometriaTramos: function (park, resultado) {
      var idx = RutaLogic.indice(park), W = RutaLogic.MAPA_W, H = RutaLogic.MAPA_H, A = RutaLogic.ANIM;
      var R_INI = 13, R_FIN = 17, CHEV = 8.5;
      return (resultado && resultado.tramos || []).map(function (t, k) {
        var p = idx[t.desde], q = idx[t.hacia];
        if (!p || !q) return null;
        var ax = p.x * W, ay = p.y * H, bx = q.x * W, by = q.y * H;
        var dx = bx - ax, dy = by - ay, L = Math.hypot(dx, dy) || 1, ux = dx / L, uy = dy / L;
        var ri = R_INI, rf = R_FIN, esc = 1;
        if (L < R_INI + R_FIN + 10) { ri = L * 0.3; rf = L * 0.3; esc = Math.max(0.5, L / (R_INI + R_FIN + 10)); }
        var x1 = ax + ux * ri, y1 = ay + uy * ri, x2 = bx - ux * rf, y2 = by - uy * rf;
        var len = Math.hypot(x2 - x1, y2 - y1);
        var delay = A.inicio + k * A.tramo;
        return {
          k: k + 1,
          desde: t.desde, hacia: t.hacia, minutos: t.minutos,
          nombreDesde: p.nombre, nombreHacia: q.nombre,
          ax: ax, ay: ay, bx: bx, by: by,
          x1: +x1.toFixed(2), y1: +y1.toFixed(2), x2: +x2.toFixed(2), y2: +y2.toFixed(2),
          len: +len.toFixed(2),
          ang: +(Math.atan2(dy, dx) * 180 / Math.PI).toFixed(2),
          esc: +esc.toFixed(3), chev: +(CHEV * esc).toFixed(2),
          mx: (p.x + q.x) / 2, my: (p.y + q.y) / 2,
          delay: +delay.toFixed(2),
          chevDelay: +(delay + A.tramo * 0.85).toFixed(2),
          llegaDelay: +(delay + A.tramo).toFixed(2)
        };
      }).filter(Boolean);
    },

    /* ---------- Entorno ---------- */
    /** Modo debug: SOLO con ?debug=1 en la URL. */
    debugActivo: function (loc) {
      try { return /[?&]debug=1(&|$)/.test((loc || root.location).search || ''); } catch (e) { return false; }
    },
    prefiereMenosMovimiento: function () {
      try { return !!(root.matchMedia && root.matchMedia('(prefers-reduced-motion: reduce)').matches); } catch (e) { return false; }
    },
    esMovil: function () {
      try { return !!(root.matchMedia && root.matchMedia('(max-width: 820px)').matches); } catch (e) { return false; }
    }
  };

  root.RutaLogic = RutaLogic;
  if (typeof module !== 'undefined' && module.exports) module.exports = RutaLogic;
})(typeof window !== 'undefined' ? window : globalThis);
