// test stand-in for Leaflet: records what the app draws
(() => { const log = window.__leaf = { polygons: [], markers: [], circles: [], fit: null, tiles: [] };
  const chain = o => Object.assign(o, { addTo() { return o; }, bindPopup(h) { o.popup = h; return o; }, on(ev, fn) { o.click = fn; return o; }, remove() {} });
  window.L = { map: el => { el.innerHTML = '<div class="leaflet-stub">map</div>'; return chain({ setView() { return this; }, invalidateSize() {}, fitBounds(b) { log.fit = b; } }); },
    tileLayer: u => { log.tiles.push(u); return chain({}); }, control: { layers: () => chain({}) },
    layerGroup: () => chain({ clearLayers() { log.polygons = []; log.markers = []; } }),
    polygon: (ll, o) => { const p = chain({ ll, o }); log.polygons.push(p); return p; },
    circleMarker: (ll, o) => { const m = chain({ ll, o }); log.markers.push(m); return m; },
    circle: (ll, o) => { const c = chain({ ll, o }); log.circles.push(c); return c; } };
})();
