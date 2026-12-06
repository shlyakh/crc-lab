// The calculations of the "my building" page, and nothing else: no page, no network.
// Loaded by the page as a classic script (window.MineCalc) and by tests/flood/test_page_mine.py through node.
// Every number comes from site/flood/data/mine/curves.json (python -m flood_lab.page_mine); none is typed here.
(function (root) {
  "use strict";
  const FOOT_M = 0.3048;

  // FEMA FAST's Specific Occupancy ID, as flood_lab.curves.hazus.specific_occupancy_id
  function specificOccupancyId(occ, stories, basement) {
    const oc = occ;
    const pre = oc !== "REL1" ? oc.slice(0, 1) + oc.slice(-(oc.length - 3)) : "RE1";
    const suf = basement ? "B" : "N";
    let n = Number(stories);
    let mid;
    if (oc.slice(0, 4) === "RES3") mid = n > 4 ? "5" : n > 2 ? "3" : "1";
    else if (oc.slice(0, 4) === "RES1") {
      n = n > 3 ? 3 : n;
      mid = n - Math.round(n) === 0 ? String(Math.round(n)) : "S";
    } else if (oc.slice(0, 4) === "RES2") mid = "1";
    else mid = n > 6 ? "H" : n > 3 ? "M" : "L";
    return pre + mid + suf;
  }

  // The curve FAST assigns, or null with the reason
  function curveFor(C, occ, stories, basement) {
    if (!occ) return { curve: null, why: "occupancy not known" };
    if (stories == null || !(stories > 0)) return { curve: null, why: "number of floors not known" };
    if (basement !== "Y" && basement !== "N") return { curve: null, why: "basement not known" };
    const id = specificOccupancyId(occ, stories, basement === "Y");
    const ddf = C.lut[id];
    if (ddf == null) return { curve: null, why: `no Hazus curve for ${id}` };
    return { curve: C.curves[String(ddf)], ddf, soid: id };
  }

  // Damage ratio at a depth on the ground (m), first floor ffhM above grade; rules BD-1..BD-4, BD-6.
  // Returns a number, or null when a rule says "not available".
  function ratioAt(curve, groundM, ffhM, basement) {
    if (!(groundM >= 0.05)) return 0; // BD-1, BD-6: dry
    const a = groundM - ffhM; // BD-2: depth above first floor
    const x = curve.depth_m, r = curve.ratio;
    if (a < x[0]) return basement === "Y" ? r[0] : basement === "N" ? 0 : null; // BD-3
    if (a > x[x.length - 1]) return null; // BD-4
    for (let i = 1; i < x.length; i++) {
      if (a <= x[i]) return r[i - 1] + ((r[i] - r[i - 1]) * (a - x[i - 1])) / (x[i] - x[i - 1]);
    }
    return r[r.length - 1];
  }

  // One row per scenario: class, depth range, damage ratio range (high null when open-ended)
  function lossRows(C, meta, rec, inputs) {
    const pick = curveFor(C, inputs.occ, inputs.storeys, inputs.basement);
    return meta.scenarios.map((s, k) => {
      const cls = rec ? rec.c[k] : 0;
      const tidal = rec && rec.t ? rec.t[k] === 1 : false;
      const row = { id: s.id, title: s.title, cls, tidal, low: 0, high: 0, openEnded: false, why: "" };
      if (cls === 0) return row;
      const [dLow, dHigh] = C.class_depth_m[String(cls)];
      row.depthLowM = dLow; row.depthHighM = dHigh;
      if (inputs.ffhM == null || !isFinite(inputs.ffhM)) return { ...row, low: null, high: null, why: "floor height above grade not known" };
      if (!pick.curve) return { ...row, low: null, high: null, why: pick.why };
      row.low = ratioAt(pick.curve, dLow, inputs.ffhM, inputs.basement);
      if (dHigh == null) { row.high = null; row.openEnded = true; }
      else row.high = ratioAt(pick.curve, dHigh, inputs.ffhM, inputs.basement);
      if (row.low == null) row.why = "outside the curve";
      return row;
    });
  }

  // Coastal (MC-4): FAST's coastal A-zone table where it has a row, else the rain curve
  function coastalCurveFor(C, occ, stories, basement) {
    const rain = curveFor(C, occ, stories, basement);
    if (!rain.soid) return { ...rain, table: "" };
    const ddf = C.lut_coastal[rain.soid];
    if (ddf == null) return { ...rain, table: "riverine (no coastal A row)" };
    return { curve: C.curves[String(ddf)], ddf, soid: rain.soid, table: "coastal A" };
  }

  // Coastal rows and expected loss a year (MC-3, MC-5). sp: a save point file (levels in m NAVD88 on
  // grid_y, central and high); groundM: the city's ground elevation, m NAVD88.
  function coastalLoss(C, coastalMeta, sp, groundM, inputs) {
    const pick = coastalCurveFor(C, inputs.occ, inputs.storeys, inputs.basement);
    const T = coastalMeta.grid_y;
    const out = { pick, why: "", rows: [], eal: { central: null, high: null } };
    if (groundM == null || !isFinite(groundM)) { out.why = "ground elevation not measured"; return out; }
    const depthAt = (band, i) => sp[band][i] - groundM;
    const canRead = pick.curve && inputs.ffhM != null && isFinite(inputs.ffhM);
    if (!pick.curve) out.why = pick.why;
    else if (!canRead) out.why = "floor height above grade not known";
    const ratio = (d) => (canRead ? ratioAt(pick.curve, d, inputs.ffhM, inputs.basement) : null);
    for (const t of coastalMeta.shown_y) {
      const i = T.indexOf(t);
      const row = { t, depth: {}, ratio: {} };
      for (const band of ["central", "high"]) { row.depth[band] = depthAt(band, i); row.ratio[band] = ratio(row.depth[band]); }
      out.rows.push(row);
    }
    if (canRead) {
      for (const band of ["central", "high"]) {
        const D = T.map((_, i) => ratio(depthAt(band, i)));
        if (D.some((d) => d == null)) continue;
        let e = 0;
        for (let i = 0; i + 1 < T.length; i++) e += (1 / T[i] - 1 / T[i + 1]) * (D[i] + D[i + 1]) / 2;
        e += (1 / T[T.length - 1]) * D[D.length - 1]; // years rarer than the cap: the cap's damage (lower bound)
        out.eal[band] = e;
      }
    }
    return out;
  }

  // CSV of the correction: one row per changed field
  const CSV_COLUMNS = ["bin", "bbl", "address", "timestamp_utc", "field", "public_value", "corrected_value", "unit", "source_note", "tier", "page_version"];
  function csvCell(v) {
    const t = v == null ? "" : String(v);
    return /[",\n\r]/.test(t) ? `"${t.replace(/"/g, '""')}"` : t;
  }
  function correctionCsv(base, changes) {
    const lines = [CSV_COLUMNS.join(",")];
    for (const c of changes) {
      const row = { ...base, field: c.field, public_value: c.public, corrected_value: c.corrected, unit: c.unit };
      lines.push(CSV_COLUMNS.map((k) => csvCell(row[k])).join(","));
    }
    return lines.join("\r\n") + "\r\n";
  }

  const api = { FOOT_M, specificOccupancyId, curveFor, coastalCurveFor, ratioAt, lossRows, coastalLoss, correctionCsv, CSV_COLUMNS };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.MineCalc = api;
})(typeof window !== "undefined" ? window : globalThis);
