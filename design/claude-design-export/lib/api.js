/* =====================================================================
   lib/api.js — RutaApi: ÚNICO punto de acceso a datos.
   Hoy es un MOCK que lee los JSON de /assets. Para conectar la API real
   basta con reemplazar el cuerpo de getPark() y postRoute():
     getPark()          -> GET  /api/park
     postRoute(request) -> POST /api/route   (body = request en JSON)
   Los componentes no cambian. Ver README.md § "Mock vs. API real".
   ===================================================================== */
(function (root) {
  'use strict';

  /** Base de assets. En el prototipo es relativa al artboard ("assets/");
      en Vite equivale a "/assets/" (carpeta public/assets). */
  var ASSET_BASE = 'assets/';

  var MOCK = {
    park: 'park.json',
    ok: 'route_ok.json',
    parcial: 'route_parcial.json',
    hora_invalida: 'route_hora_invalida.json'
  };

  /** Resuelve un asset: usa el mapa de recursos del exportador si existe. */
  function assetUrl(nombre) {
    var p = ASSET_BASE + nombre;
    var r = root.__resources;
    if (r) return r[p] || r['/' + p] || r['./' + p] || p;
    return p;
  }

  function getJSON(url) {
    return fetch(url).then(function (r) {
      if (!r.ok) throw new Error('HTTP ' + r.status + ' ' + url);
      return r.json();
    });
  }

  var parkPromise = null;

  /** getPark() -> contenido de park.json  (API real: GET /api/park) */
  function getPark() {
    if (!parkPromise) {
      parkPromise = getJSON(assetUrl(MOCK.park)).catch(function (e) { parkPromise = null; throw e; });
    }
    return parkPromise;
  }

  /** postRoute(request, escenario?) -> RouteResponse  (API real: POST /api/route)
      request   = { fecha, hora_inicio, seleccion: [ids en orden de selección] }
      escenario = 'ok' | 'parcial' | 'hora_invalida'  — SOLO mock (?debug=1).
      Reglas del mock (§4.6):
        1. hora fuera del horario de la fecha      -> route_hora_invalida.json
        2. fecha + conjunto de selección = _request de route_parcial.json -> route_parcial.json
        3. cualquier otro caso                     -> route_ok.json */
  function postRoute(request, escenario) {
    if (escenario && MOCK[escenario]) return getJSON(assetUrl(MOCK[escenario]));
    return getPark().then(function (park) {
      var L = root.RutaLogic;
      var f = L.buscarFecha(park, request.fecha);
      if (!L.validarHora(request.hora_inicio, f).ok) return getJSON(assetUrl(MOCK.hora_invalida));
      return getJSON(assetUrl(MOCK.parcial)).then(function (parcial) {
        var r = parcial._request;
        if (r && r.fecha === request.fecha && L.mismoConjunto(r.seleccion, request.seleccion)) return parcial;
        return getJSON(assetUrl(MOCK.ok));
      });
    });
  }

  var RutaApi = { getPark: getPark, postRoute: postRoute, assetUrl: assetUrl, ESCENARIOS: ['ok', 'parcial', 'hora_invalida'] };
  root.RutaApi = RutaApi;
  if (typeof module !== 'undefined' && module.exports) module.exports = RutaApi;
})(typeof window !== 'undefined' ? window : globalThis);
