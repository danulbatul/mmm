// Run the release script with a minimal browser stub at its real physics tick.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const laterRoutes = require('./check_routes.json');

const handlers = new Map();
const saved = new Map();
const canvas = {
  style: {},
  getContext: () => ({}),
  addEventListener() {},
  focus() {}
};
const window = {
  innerWidth: 960, innerHeight: 540, location: { hash: '#debug' },
  addEventListener: (name, fn) => handlers.set(name, fn),
  localStorage: { getItem: key => saved.get(key), setItem: (key, value) => saved.set(key, value) }
};
let fullscreenRequests = 0;
const document = {
  getElementById: () => canvas,
  addEventListener() {},
  fullscreenEnabled: true,
  documentElement: { requestFullscreen() { fullscreenRequests++; } }
};
const file = process.argv[2] || path.join(__dirname, 'index.html');
const html = fs.readFileSync(file, 'utf8');
const source = html.match(/<script>([\s\S]*?)<\/script>/)[1];
const script = source.replace(/\}\)\(\);\s*$/, `
  return {
    update, fmtTime, pl, save, STEP,
    get level() { return lv; },
    get state() { return state; },
    get deaths() { return deaths; }
  };
})();`);
const game = vm.runInNewContext(script, { window, document, performance, requestAnimationFrame() {} });
const key = (code, down = true) => handlers.get(down ? 'keydown' : 'keyup')({ code, preventDefault() {} });
const tick = frames => { for (let i = 0; i < frames; i++) game.update(game.STEP); };

assert.equal(window.__itt, undefined);
assert.equal(game.fmtTime(59.96), '1:00.0');
assert.equal(game.fmtTime(60.97), '1:01.0');
assert.equal(game.state, 'title');
key('KeyF');
assert.equal(fullscreenRequests, process.argv.includes('--host-fullscreen') ? 0 : 1);
assert.equal(game.state, 'title');
key('Enter');
assert.equal(game.state, 'play');
tick(10);
const start = game.pl.x;
key('KeyN');
tick(100);
assert.equal(game.level.idx, 0, 'the release must disable the test skip');
key('ArrowRight');
tick(35);
key('ArrowRight', false);
assert(game.pl.x > start + 40, 'keyboard movement');
const floor = game.pl.y;
key('Space');
tick(18);
key('Space', false);
assert(game.pl.y < floor - 45, 'keyboard jump');
key('Escape');
assert.equal(game.state, 'pause');
key('Escape');
assert.equal(game.state, 'play');
key('KeyR');
assert.equal(game.pl.x, game.level.spawn.x);
game.pl.y = game.level.h + 70;
tick(1);
assert.equal(game.deaths, 1);
assert.equal(game.pl.x, game.level.spawn.x);

// Clear the first rule with ordinary directional and jump input.
key('ArrowRight');
let holdingJump = false;
for (let i = 0; i < 1500 && game.level.idx === 0; i++) {
  if (game.pl.onGround && holdingJump) {
    key('Space', false);
    holdingJump = false;
  }
  const ground = game.pl.ground;
  if (ground && game.pl.x > ground.x + ground.w - 27 && ground.x < game.level.exit.x - 180) {
    key('Space');
    holdingJump = true;
  }
  tick(1);
}
key('ArrowRight', false);
key('Space', false);
assert.equal(game.deaths, 1, 'the first rule should be clearable without another death');
assert.equal(game.level.idx, 1, 'the first rule advances through ordinary play');

function replayRule(maxFrames, runWindows, jumpWindows, leftWindows = []) {
  const rule = game.level.idx;
  const initialDeaths = game.deaths;
  const controls = [
    { code: 'ArrowLeft', windows: leftWindows, held: false },
    { code: 'ArrowRight', windows: runWindows, held: false },
    { code: 'Space', windows: jumpWindows, held: false }
  ];
  for (let frame = 0; frame < maxFrames && game.state === 'play' &&
    game.level.idx === rule && game.deaths === initialDeaths; frame++) {
    for (const control of controls) {
      const held = control.windows.some(([start, end]) => frame >= start && frame < end);
      if (held !== control.held) {
        key(control.code, held);
        control.held = held;
      }
    }
    tick(1);
  }
  for (const { code } of controls) key(code, false);
  assert.equal(game.deaths, initialDeaths, `Rule ${rule + 1} route should avoid every hazard`);
  if (rule === 11) {
    assert.equal(game.state, 'ending', 'Rule 12 should reach the ending through ordinary play');
  } else {
    assert.equal(game.level.idx, rule + 1, `Rule ${rule + 1} should advance through ordinary play`);
  }
}

// The windows in these replays are [press, release) at the game's 120 Hz physics tick.
replayRule(1050, [[0, 1050]], [
  [40, 44], [104, 108], [160, 172], [236, 248], [296, 300],
  [368, 380], [500, 504], [616, 620], [652, 668], [716, 724]
]);

// Rule 3 requires waiting for bridge phases, including a pause on the solid center platform.
replayRule(1550, [
  [0, 156], [168, 320], [360, 380], [388, 392],
  [788, 908], [912, 916], [944, 1000], [1020, 1308]
], [
  [72, 80], [144, 148], [240, 268], [284, 288], [404, 408], [828, 836],
  [900, 904], [920, 936], [968, 972], [1016, 1020], [1112, 1148], [1208, 1212]
]);

for (const route of laterRoutes) {
  assert.equal(game.level.idx, route.rule - 1);
  replayRule(route.frames + 130, route.right, route.jump, route.left);
}
assert.equal(game.state, 'ending');
const progress = JSON.parse(saved.get('inThisTown.save.v1'));
assert.equal(progress.furthest, 11);
assert.equal(progress.cleared, true);
assert(progress.best > 0);
console.log(`Gameplay checks passed for controls, respawn, all 12 rule clears, the ending, and save data (saved time ${game.fmtTime(progress.best)}).`);
