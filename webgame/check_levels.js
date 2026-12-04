#!/usr/bin/env node
// check_levels.js - automated beatability check for "In This Town".
// Usage:  node check_levels.js
//
// It extracts the block between "/* ==== LEVEL DATA BEGIN ==== */" and
// "/* ==== LEVEL DATA END ==== */" from index.html (physics constants, level data
// and the collision helpers the game itself uses) and checks every level:
//   1. every consecutive gap along the intended route is within 85% of the
//      maximum jump height and of the maximum jump distance at that height
//   2. static hazards sitting on the route (spikes, green blocks) can be jumped
//      over with the same 85% margin
//   3. moving hazards (sliding walls, clock hands) leave a window in which a
//      player running at full speed along the floor gets through untouched,
//      and there is a safe spot to wait between consecutive ones
//   4. rule 3 timing: a jump between the two bridge groups fits the windows
// Exit code 0 when everything passes, 1 otherwise.
'use strict';
const fs = require('fs');
const path = require('path');

const src = fs.readFileSync(path.join(__dirname, 'index.html'), 'utf8');
const m = src.match(/\/\* ==== LEVEL DATA BEGIN ==== \*\/([\s\S]*?)\/\* ==== LEVEL DATA END ==== \*\//);
if (!m) { console.error('Could not find the LEVEL DATA block in index.html'); process.exit(2); }
const api = new Function(m[1] + '\nreturn { PHYS, LEVELS, SOLID, expandPlats, sliderRect, barHits, togOn, hurtBox };')();
const { PHYS, LEVELS, SOLID, expandPlats, sliderRect, barHits, hurtBox } = api;
const T = PHYS.T, MARGIN = 0.85, DT = PHYS.step;

function jumpModel(gm) {
  const g = PHYS.gravity * gm, gf = PHYS.fallGravity * gm, v = PHYS.jumpV;
  const H = v * v / (2 * g), tUp = v / g;
  const airtime = dy => dy > H ? NaN : tUp + Math.sqrt(2 * (H - dy) / gf);
  return {
    g, gf, H, tUp, airtime,
    reach: dy => dy > H ? 0 : PHYS.run * airtime(dy),
    // how long the feet stay at least hh above the take-off height
    timeAbove: hh => {
      if (hh > H) return 0;
      const t1 = (v - Math.sqrt(v * v - 2 * g * hh)) / g;
      const t2 = tUp + Math.sqrt(2 * (H - hh) / gf);
      return t2 - t1;
    },
    // shortest time to rise dy (needed to land on something higher)
    riseTime: dy => dy <= 0 ? 0 : (v - Math.sqrt(Math.max(0, v * v - 2 * g * dy))) / g
  };
}

const fmt = (n, d = 0) => n.toFixed(d);
let failures = 0;
const fail = msg => { failures++; console.log('    FAIL  ' + msg); };

// Physics summary
const base = jumpModel(1);
console.log('Physics: run ' + PHYS.run + ' px/s, jump ' + PHYS.jumpV + ' px/s, gravity ' + PHYS.gravity + ' up / ' + PHYS.fallGravity + ' down px/s^2, step 1/' + Math.round(1 / PHYS.step) + ' s');
console.log('  max jump height  ' + fmt(base.H, 1) + ' px (' + fmt(base.H / T, 2) + ' tiles)   limit used: ' + fmt(base.H * MARGIN, 1) + ' px');
console.log('  max jump distance (same height) ' + fmt(base.reach(0), 1) + ' px (' + fmt(base.reach(0) / T, 2) + ' tiles)   limit used: ' + fmt(base.reach(0) * MARGIN, 1) + ' px');
console.log('  airtime (same height) ' + fmt(base.airtime(0), 3) + ' s');
console.log('');

if (LEVELS.length !== 12) fail('expected 12 levels, found ' + LEVELS.length);

LEVELS.forEach((L, li) => {
  const gm = L.grav || 1, J = jumpModel(gm);
  console.log('Rule ' + (li + 1) + ': ' + L.rule + (gm !== 1 ? '   [gravity x' + gm + ': max height ' + fmt(J.H, 1) + ' px, max distance ' + fmt(J.reach(0), 1) + ' px]' : ''));
  const before = failures;
  const plats = expandPlats(L).map(p => ({ x: p.x * T, y: p.y * T, w: p.w * T, h: p.h * T, t: p.t || 'solid', g: p.g || 0, v: p.v || 0, nr: !!p.nr }));
  const route = plats.filter(p => SOLID[p.t] && !p.nr);
  if (route.length < 2) { fail('route has fewer than 2 platforms'); return; }

  // spawn and exit sit on the first / last route platform
  const sx = L.spawn[0] * T, sy = L.spawn[1] * T, ex = L.exit[0] * T, ey = L.exit[1] * T;
  const first = route[0], lastP = route[route.length - 1];
  if (!(sx >= first.x && sx + PHYS.pw <= first.x + first.w && Math.abs(sy - first.y) < 0.5)) fail('spawn is not on the first route platform');
  if (!(ex >= lastP.x && ex + 30 <= lastP.x + lastP.w && Math.abs(ey - lastP.y) < 0.5)) fail('exit is not on the last route platform');
  if (ex < 0 || ex > L.w * T) fail('exit outside level');

  // 1. gaps
  let worst = 0, worstTxt = '';
  for (let i = 0; i + 1 < route.length; i++) {
    const A = route[i], B = route[i + 1];
    const dx = Math.max(0, B.x - (A.x + A.w), A.x - (B.x + B.w));
    const dy = A.y - B.y; // + means B is higher
    const maxH = J.H * MARGIN;
    if (dy > maxH) { fail('step ' + (i + 1) + ': rise ' + fmt(dy) + ' px > ' + fmt(maxH) + ' px'); continue; }
    const lim = J.reach(dy) * MARGIN;
    const use = dx / lim;
    if (use > worst) { worst = use; worstTxt = 'step ' + (i + 1) + ' gap ' + fmt(dx) + ' px, rise ' + fmt(dy) + ' px, limit ' + fmt(lim) + ' px'; }
    if (dx > lim) fail('step ' + (i + 1) + ': gap ' + fmt(dx) + ' px > ' + fmt(lim) + ' px (rise ' + fmt(dy) + ')');
    // overlapping platforms stacked above each other need a jump-through platform
    const overlapX = B.x < A.x + A.w && B.x + B.w > A.x;
    if (overlapX && dy > 0 && B.t !== 'oneway') {
      const roomL = B.x - A.x, roomR = (A.x + A.w) - (B.x + B.w);
      if (Math.max(roomL, roomR) < PHYS.pw * 2) fail('step ' + (i + 1) + ': solid platform directly overhead with no room to jump around it');
    }
    // 4. rule 3 bridge timing
    if (A.t === 'tog' || B.t === 'tog') {
      const tMin = Math.max(dx / PHYS.run, J.riseTime(Math.max(0, dy)));
      const half = PHYS.togHalf;
      if (A.t === 'tog' && B.t === 'tog') {
        const window = A.g === B.g ? half : 2 * half;
        if (!(tMin < window)) fail('step ' + (i + 1) + ': toggle jump needs ' + fmt(tMin, 2) + ' s, window ' + fmt(window, 2) + ' s');
      } else if (!(tMin < half)) fail('step ' + (i + 1) + ': cannot cross onto/off a bridge within its ' + half + ' s window');
    }
  }
  console.log('    gaps: ' + (route.length - 1) + ' steps, tightest uses ' + fmt(worst * 100) + '% of the 85% limit (' + worstTxt + ')');

  // 2. static hazards on the route
  let obstacles = 0;
  for (const h of (L.haz || [])) {
    if (h.t !== 'spike' && h.t !== 'green') continue;
    if (h.dir && h.dir !== 'up') continue;
    const hx = h.x * T, hy = h.y * T, hw = h.w * T, hh = h.h * T;
    const on = route.find(p => Math.abs(p.y - (hy + hh)) < 0.5 && hx >= p.x - 0.5 && hx + hw <= p.x + p.w + 0.5);
    if (!on) continue;
    obstacles++;
    const need = hw + PHYS.pw;
    const can = J.timeAbove(hh) * PHYS.run * MARGIN;
    if (hh > J.H * MARGIN || need > can) fail(h.t + ' at x=' + h.x + ' (' + fmt(hw) + 'x' + fmt(hh) + ' px) cannot be cleared: needs ' + fmt(need) + ' px above ' + fmt(hh) + ' px, can do ' + fmt(can));
    const roomBefore = hx - on.x, roomAfter = on.x + on.w - (hx + hw);
    if (roomBefore < PHYS.pw && roomAfter < PHYS.pw) fail(h.t + ' at x=' + h.x + ' leaves no room to stand on its platform');
  }
  if (obstacles) console.log('    obstacles on the route: ' + obstacles + ' (all clearable)'.replace(' (all clearable)', failures === before ? ' (all clearable)' : ''));

  // 3. moving hazards: simulate running through at full speed
  const movers = (L.haz || []).filter(h => h.t === 'slider' || h.t === 'bar');
  const spans = [];
  for (const h of movers) {
    const period = h.t === 'bar' ? 2 * Math.PI / Math.abs(h.spd) : h.per;
    const cxp = h.t === 'bar' ? h.x * T : (h.x + h.w / 2 + (h.dx || 0) / 2) * T;
    const topY = h.t === 'bar' ? h.y * T : h.y * T;
    const under = route.filter(p => p.x <= cxp && p.x + p.w >= cxp && p.y > topY).sort((a, b) => a.y - b.y)[0];
    const label = h.t + ' at x=' + h.x;
    if (!under) { fail(label + ': no route platform under it'); continue; }
    const py = under.y - PHYS.ph;
    const hitAt = (x, t) => h.t === 'bar' ? barHits(h, t, hurtBox(x, py)) : (() => {
      const r = sliderRect(h, t), b = hurtBox(x, py);
      return b.x < r.x + r.w && b.x + b.w > r.x && b.y < r.y + r.h && b.y + b.h > r.y;
    })();
    // footprint: x range where the hazard can ever touch a player standing on the floor
    let fmin = Infinity, fmax = -Infinity;
    for (let x = under.x - 200; x <= under.x + under.w + 200; x += 2) {
      for (let t = 0; t < period; t += period / 240) if (hitAt(x, t)) { fmin = Math.min(fmin, x); fmax = Math.max(fmax, x + PHYS.pw); break; }
    }
    if (fmin === Infinity) { console.log('    ' + label + ': never reaches the floor'); continue; }
    if (fmin < under.x || fmax > under.x + under.w) fail(label + ': danger zone [' + fmt(fmin) + ', ' + fmt(fmax) + '] runs past its platform [' + fmt(under.x) + ', ' + fmt(under.x + under.w) + ']');
    const x0 = fmin - PHYS.pw - 1, x1 = fmax + 1, dur = (x1 - x0) / PHYS.run;
    let ok = 0, total = 0;
    for (let s = 0; s < period; s += DT) {
      total++;
      let hit = false;
      for (let t = 0; t <= dur + 1e-9; t += DT) { if (hitAt(x0 + PHYS.run * t, s + t)) { hit = true; break; } }
      if (!hit) ok++;
    }
    const frac = ok / total;
    if (ok === 0) fail(label + ': no safe moment to run through');
    else console.log('    ' + label + ': safe to run through ' + fmt(frac * 100) + '% of the time (period ' + fmt(period, 2) + ' s, danger zone ' + fmt(fmax - fmin) + ' px)');
    if (frac > 0 && frac < 0.15) fail(label + ': safe window too small (' + fmt(frac * 100) + '%)');
    spans.push({ under, fmin, fmax, label });
  }
  spans.sort((a, b) => a.fmin - b.fmin);
  for (let i = 0; i + 1 < spans.length; i++) {
    const a = spans[i], b = spans[i + 1];
    if (a.under !== b.under) continue;
    const room = b.fmin - a.fmax;
    if (room < PHYS.pw + 10) fail(a.label + ' and ' + b.label + ': only ' + fmt(room) + ' px of safe floor between them');
  }

  // conveyors must leave the player able to make progress
  for (const p of route) if (p.t === 'conv' && Math.abs(p.v) > PHYS.run * 0.7) fail('conveyor at x=' + p.x / T + ' too fast (' + p.v + ' px/s)');

  console.log('    ' + (failures === before ? 'PASS' : 'FAILED'));
});

console.log('');
if (failures) { console.log(failures + ' problem(s) found.'); process.exit(1); }
console.log('All ' + LEVELS.length + ' levels pass.');
