#!/usr/bin/env node
// Launcher of the one-click overview of the LOCAL Simpl-Open lab: serves the cheat sheet with passwords on
// http://127.0.0.1:18899 and logs you in automatically when you click a "log in as" button or a box
// of the overview. Every login identity (e.g. Provider t.w) gets its own Chrome window and profile, so
// sessions of different users at the same agent never collide, and a second click opens at once.
//
//   ./demo-launcher.mjs            start (then open http://127.0.0.1:18899)
//   ./demo-launcher.mjs --test     log in to every link headless and report PASS/FAIL, then exit
//
// Once: npm install (playwright-core; uses your installed Google Chrome, no browser download).
//
// Runs ./demo-stand.py on start (passwords change with every deployment), and again on /refresh
// (button "refresh passwords" on the page). --no-refresh skips that and serves the files as they are.
// Test environment only: listens on 127.0.0.1, never prints passwords.
import { createRequire } from 'node:module';
import { createServer } from 'node:http';
import { readFileSync, mkdirSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import { homedir } from 'node:os';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
let chromium;   // playwright-core: from ./node_modules (npm install next to this script) or from screenshot-tool/
for (const base of ['package.json', 'screenshot-tool/package.json']) {
  try { ({ chromium } = createRequire(join(here, base))('playwright-core')); break; } catch { /* try the next place */ }
}
if (!chromium) { console.error(`playwright-core is missing: run "npm install" in ${here}`); process.exit(1); }
const PORT = Number(process.env.PORT || 18899);
const CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const PROFILES = join(homedir(), 'Library/Caches/simpl-demo-browser');
const TEST = process.argv.includes('--test');
const refresh = () => {
  const t = Date.now();
  const out = execFileSync('python3', [join(here, 'demo-stand.py')], { cwd: here, encoding: 'utf8', timeout: 180000 });
  return { ms: Date.now() - t, summary: out.trim().split('\n').pop() };
};

const load = () => JSON.parse(readFileSync(join(here, 'DEMO-STAND-CREDENTIALS.json'), 'utf8'));
const isKeycloak = (u) => /\/realms\/[^/]+\/protocol\/openid-connect\/(auth|login)|\/login-actions\//.test(u);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

// ------------------------------------------------------------------ logins per kind
async function keycloak(page, user, pw) {
  // SPAs redirect to Keycloak only after their JavaScript ran (1–3 s): watch the URL for 5 s. If no login
  // page came (already logged in, or a public page), answer at once but keep watching for 20 s in the
  // background, in case a slow page redirects later.
  const end = Date.now() + 5000;
  while (Date.now() < end && !isKeycloak(page.url())) await sleep(200);
  if (!isKeycloak(page.url())) {
    if (!page.__late) {
      page.__late = true;
      page.waitForURL((u) => isKeycloak(u.toString()), { timeout: 20000 }).then(() => fillKeycloak(page, user, pw)).catch(() => {});
    }
    return 'no login asked';
  }
  return fillKeycloak(page, user, pw);
}
async function fillKeycloak(page, user, pw) {
  await page.waitForSelector('#username', { timeout: 20000 });
  await page.fill('#username', user);
  await page.fill('#password', pw);
  await Promise.all([page.waitForURL((u) => !isKeycloak(u.toString()), { timeout: 45000 }), page.click('#kc-login')]);
  return 'logged in';
}
async function argocd(page, user, pw) {
  await page.waitForLoadState('domcontentloaded');
  const f = page.locator('input[name="username"]');
  try { await f.waitFor({ timeout: 12000 }); } catch { return 'no login asked'; }
  await f.fill(user);
  await page.fill('input[name="password"]', pw);
  await Promise.all([page.waitForURL((u) => !/\/login/.test(u.pathname), { timeout: 30000 }), page.click('button[type="submit"]')]);
  return 'logged in';
}
async function openbao(page, _user, token) {
  await page.waitForLoadState('domcontentloaded');
  const f = page.locator('input[name="token"], #token');
  try { await f.first().waitFor({ timeout: 15000 }); } catch { return 'no login asked'; }
  await f.first().fill(token);
  await Promise.all([page.waitForURL((u) => !/\/auth/.test(u.toString()), { timeout: 30000 }),
    page.locator('button[type="submit"], #auth-submit').first().click()]);
  return 'logged in';
}
async function onboarding(page, user, pw) {
  // the applicant portal starts on a public info page; its button leads to Keycloak (realm onboarding)
  const b = page.getByText('Access the onboarding portal');
  try { await b.waitFor({ timeout: 15000 }); await b.click(); } catch { /* already past the info page */ }
  return keycloak(page, user, pw);
}
const LOGIN = { keycloak, onboarding, 'keycloak-admin': keycloak, argocd, openbao, basic: async () => 'basic auth', none: async () => 'no login' };

// ------------------------------------------------------------------ one browser context per identity
const contexts = new Map();
async function contextFor(key, opts, headless) {
  if (!headless && contexts.has(key)) return contexts.get(key);
  const dir = join(PROFILES, (headless ? 'test-' : '') + key.replace(/[^a-z0-9.@-]+/gi, '_'));
  mkdirSync(dir, { recursive: true });
  const ctx = await chromium.launchPersistentContext(dir, {
    executablePath: CHROME, headless, viewport: headless ? { width: 1400, height: 900 } : null,
    ignoreDefaultArgs: ['--enable-automation'], args: ['--no-first-run', '--no-default-browser-check'],
    httpCredentials: opts.basic ? { username: opts.basic[0], password: opts.basic[1] } : undefined,
  });
  // a small badge in every page: which identity this window is
  await ctx.addInitScript((label) => {
    addEventListener('DOMContentLoaded', () => {
      if (window.top !== window) return;
      const b = document.createElement('div');
      b.textContent = label;
      b.style.cssText = 'position:fixed;left:10px;bottom:10px;z-index:2147483647;font:600 12px sans-serif;background:#1d1d24cc;color:#fff;padding:4px 9px;border-radius:10px;pointer-events:none';
      document.documentElement.appendChild(b);
    });
  }, opts.label);
  if (!headless) { contexts.set(key, ctx); ctx.on('close', () => contexts.delete(key)); }
  return ctx;
}

function target(data, id, user) {
  const e = data.endpoints.find((x) => x.id === id);
  if (!e) throw new Error(`unknown endpoint ${id}`);
  const u = e.users.find((x) => x.user === user) || e.users[0];
  if (!u) throw new Error(`no login for ${id}`);
  const pw = data.passwords[u.pw] || '';
  const key = `${e.agent}:${u.user}`;
  return { e, u, pw, key, opts: { label: `${e.agentName} · ${u.user}`, basic: e.kind === 'basic' ? [u.user, pw] : null } };
}

async function open(id, user, headless = false) {
  const data = load();
  const { e, u, pw, key, opts } = target(data, id, user);
  const ctx = await contextFor(key, opts, headless);
  const page = headless ? (ctx.pages()[0] || await ctx.newPage()) : await ctx.newPage();
  const t0 = Date.now();
  const resp = await page.goto(e.url, { waitUntil: 'commit', timeout: 60000 });
  const tGoto = Date.now() - t0;
  if (!headless) page.bringToFront().catch(() => {});
  const how = await LOGIN[e.kind](page, u.user, pw);
  const tLogin = Date.now() - t0;
  return { page, ctx, how, status: resp?.status() ?? 0, ms: Date.now() - t0, tGoto, tLogin, e, u };
}

// ------------------------------------------------------------------ test mode
async function test() {
  const data = load();
  const rows = [];
  for (const e of data.endpoints) {
    if (!e.url.startsWith('https://')) continue;
    for (const u of e.users.length ? e.users : [{ user: '' }]) {
      let r = { id: e.id, user: u.user || '-', ok: false, note: '' };
      try {
        if (!u.user) { // plain link without login
          const ctx = await chromium.launch({ executablePath: CHROME, headless: true });
          const p = await ctx.newPage(); const s = (await p.goto(e.url, { timeout: 30000 }))?.status() ?? 0;
          r.ok = s > 0 && s < 500; r.note = `HTTP ${s} (no login, API)`; await ctx.close(); rows.push(r); continue;
        }
        const o = await open(e.id, u.user, true);
        await o.page.waitForLoadState('networkidle', { timeout: 20000 }).catch(() => {});
        await sleep(1500);
        const url = o.page.url();
        const text = (await o.page.locator('body').innerText().catch(() => '')).slice(0, 4000);
        const bad = /access denied|invalid username or password|forbidden|unauthori[sz]ed|503 Service|Bad Gateway/i.exec(text);
        const stillLogin = isKeycloak(url) || (e.kind === 'argocd' && /\/login/.test(url)) || (e.kind === 'openbao' && /\/auth\b/.test(url));
        r.ok = !bad && !stillLogin && o.status < 500;
        r.note = `${o.how}, ${o.ms} ms, ${new URL(url).host}${new URL(url).pathname}` + (bad ? `, page says "${bad[0]}"` : '') + (stillLogin ? ', still on the login page' : '');
        if (process.env.SHOTS) await o.page.screenshot({ path: join(process.env.SHOTS, `${e.id}-${u.user}.png`) }).catch(() => {});
        await o.ctx.close();
      } catch (err) { r.note = String(err.message || err).split('\n')[0].slice(0, 160); }
      rows.push(r);
      console.log(`${r.ok ? 'PASS' : 'FAIL'}  ${r.id.padEnd(10)} ${r.user.padEnd(30)} ${r.note}`);
    }
  }
  const pass = rows.filter((r) => r.ok).length;
  console.log(`\n${pass}/${rows.length} links log in and open`);
  process.exit(pass === rows.length ? 0 : 1);
}

// ------------------------------------------------------------------ server
function serve() {
  createServer(async (req, res) => {
    const url = new URL(req.url, `http://127.0.0.1:${PORT}`);
    try {
      if (url.pathname === '/' || url.pathname === '/index.html') {
        res.writeHead(200, { 'content-type': 'text/html; charset=utf-8', 'cache-control': 'no-store' });
        return res.end(readFileSync(join(here, 'DEMO-STAND-CREDENTIALS.html')));
      }
      if (url.pathname === '/refresh') {
        const r = refresh();
        console.log(`refreshed in ${r.ms} ms: ${r.summary}`);
        res.writeHead(200, { 'content-type': 'application/json' });
        return res.end(JSON.stringify({ ok: true, ...r }));
      }
      if (url.pathname === '/open') {
        const o = await open(url.searchParams.get('id'), url.searchParams.get('user'));
        res.writeHead(200, { 'content-type': 'application/json' });
        return res.end(JSON.stringify({ ok: true, how: o.how, user: o.u.user, ms: o.ms, goto: o.tGoto, login: o.tLogin }));
      }
      res.writeHead(404); res.end('not found');
    } catch (err) {
      res.writeHead(500, { 'content-type': 'application/json' });
      res.end(JSON.stringify({ ok: false, error: String(err.message || err).split('\n')[0] }));
    }
  }).listen(PORT, '127.0.0.1', () => console.log(`demo launcher: http://127.0.0.1:${PORT}  (Ctrl-C to stop)`));
}

async function quit() { await Promise.allSettled([...contexts.values()].map((c) => c.close())); process.exit(0); }
process.on('SIGTERM', quit); process.on('SIGINT', quit);
if (!process.argv.includes('--no-refresh')) {
  try { const r = refresh(); console.log(`cheat sheet regenerated from the cluster (${r.ms} ms): ${r.summary}`); }
  catch (e) { console.log(`could not regenerate the cheat sheet (${String(e.message).split('\n')[0]}); serving the last one`); }
}
if (TEST) test(); else serve();
