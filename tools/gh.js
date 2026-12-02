#!/usr/bin/env node
/*
 * Shared, rate-limit-safe research fetcher.
 *
 * Why this exists: unauthenticated GitHub allows only 10 search requests/minute
 * and 60 core requests/hour, counted per IP and shared by every process on this
 * machine. Multiple research agents hammering the API produce 403s and
 * half-finished reports. This script serialises all callers through a lockfile,
 * caches every response by URL, and backs off on rate limits instead of failing.
 *
 * Usage:
 *   node tools/gh.js search-repos "whatsapp order bot" --min-stars 100 --limit 20
 *   node tools/gh.js search-code  "pattern" --limit 10          (uses code search)
 *   node tools/gh.js repo  owner/name
 *   node tools/gh.js readme owner/name
 *   node tools/gh.js web   https://example.com/page --max 8000
 *   node tools/gh.js hn    "query terms" --limit 10             (Hacker News, unlimited)
 *   node tools/gh.js rate
 *
 * All commands print JSON to stdout. Errors print JSON {error:...} and exit 1.
 * Set GH_TOKEN in the environment to raise limits 10x-80x (optional).
 */
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');

const CACHE = path.join(__dirname, '..', '.research-cache');
const LOCK = path.join(CACHE, '.lock');
const TOKEN = process.env.GH_TOKEN || process.env.GITHUB_TOKEN || '';

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const key = (s) => crypto.createHash('sha1').update(s).digest('hex').slice(0, 20);

function mkdirs() { fs.mkdirSync(CACHE, { recursive: true }); }

function cacheGet(k) {
  const p = path.join(CACHE, k + '.json');
  if (fs.existsSync(p)) {
    try { return JSON.parse(fs.readFileSync(p, 'utf8')); } catch { return null; }
  }
  return null;
}
function cacheSet(k, v) {
  fs.writeFileSync(path.join(CACHE, k + '.json'), JSON.stringify(v));
}

// --- cross-process lock so parallel agents share one quota instead of racing it
async function withLock(fn, tries = 300) {
  mkdirs();
  for (let i = 0; i < tries; i++) {
    try {
      const fd = fs.openSync(LOCK, 'wx');
      fs.writeSync(fd, String(process.pid));
      fs.closeSync(fd);
      try { return await fn(); } finally { try { fs.unlinkSync(LOCK); } catch {} }
    } catch (e) {
      if (e.code !== 'EEXIST') throw e;
      // stale lock: older than 120s
      try {
        const st = fs.statSync(LOCK);
        if (Date.now() - st.mtimeMs > 120000) { fs.unlinkSync(LOCK); continue; }
      } catch {}
      await sleep(120 + Math.floor(Math.random() * 120));
    }
  }
  throw new Error('could not acquire research lock');
}

function headers(extra = {}) {
  const h = { 'user-agent': 'infer-a-thon-research', 'accept': 'application/vnd.github+json', ...extra };
  if (TOKEN) h.authorization = 'Bearer ' + TOKEN;
  return h;
}

// Fetch with rate-limit awareness. Retries on 403/429 using reset headers.
async function ghFetch(url, { retries = 6, raw = false } = {}) {
  const k = 'gh_' + key(url);
  const hit = cacheGet(k);
  if (hit) return hit;

  for (let attempt = 0; attempt <= retries; attempt++) {
    let res, body;
    try {
      res = await fetch(url, { headers: headers(), signal: AbortSignal.timeout(45000) });
      const text = await res.text();
      body = raw ? text : (text ? JSON.parse(text) : null);
    } catch (e) {
      if (attempt === retries) throw new Error('fetch failed: ' + e.message);
      await sleep(2000 * (attempt + 1));
      continue;
    }

    if (res.ok) { cacheSet(k, body); return body; }

    const remaining = res.headers.get('x-ratelimit-remaining');
    const reset = res.headers.get('x-ratelimit-reset');
    const retryAfter = res.headers.get('retry-after');

    if (res.status === 403 || res.status === 429) {
      let waitMs = 20000 * (attempt + 1);
      if (retryAfter) waitMs = (Number(retryAfter) + 1) * 1000;
      else if (reset && remaining === '0') {
        waitMs = Math.max(2000, (Number(reset) * 1000 - Date.now()) + 1500);
      } else if (String(JSON.stringify(body)).includes('secondary rate limit')) {
        waitMs = 45000;
      }
      waitMs = Math.min(waitMs, 120000);
      if (attempt < retries) { await sleep(waitMs); continue; }
      throw new Error('rate limited after retries (' + res.status + ')');
    }
    if (res.status === 404) return { error: 'not_found', url };
    if (res.status >= 500) {
      if (attempt < retries) { await sleep(3000 * (attempt + 1)); continue; }
    }
    throw new Error('HTTP ' + res.status + ' ' + String(JSON.stringify(body)).slice(0, 300));
  }
}

function parseArgs(argv) {
  const a = { _: [] };
  for (let i = 0; i < argv.length; i++) {
    const v = argv[i];
    if (v.startsWith('--')) { a[v.slice(2)] = (argv[i + 1] && !argv[i + 1].startsWith('--')) ? argv[++i] : true; }
    else a._.push(v);
  }
  return a;
}

// Trim a GitHub repo object down to what a research report needs.
function slimRepo(r) {
  return {
    full_name: r.full_name,
    stars: r.stargazers_count,
    forks: r.forks_count,
    language: r.language,
    updated: (r.pushed_at || '').slice(0, 10),
    created: (r.created_at || '').slice(0, 10),
    archived: r.archived,
    license: r.license && r.license.spdx_id,
    desc: (r.description || '').slice(0, 260),
    url: r.html_url,
    topics: r.topics || [],
  };
}

function stripHtml(html) {
  return html
    .replace(/<script[\s\S]*?<\/script>/gi, ' ')
    .replace(/<style[\s\S]*?<\/style>/gi, ' ')
    .replace(/<noscript[\s\S]*?<\/noscript>/gi, ' ')
    .replace(/<\/(p|div|li|h[1-6]|tr|br)>/gi, '\n')
    .replace(/<[^>]+>/g, ' ')
    .replace(/&nbsp;/g, ' ').replace(/&amp;/g, '&').replace(/&lt;/g, '<')
    .replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&#39;/g, "'")
    .replace(/[ \t]{2,}/g, ' ')
    .replace(/\n{3,}/g, '\n\n')
    .trim();
}

async function main() {
  const [cmd, ...rest] = process.argv.slice(2);
  const a = parseArgs(rest);

  if (!cmd) throw new Error('no command. try: rate | search-repos | repo | readme | web | hn');

  if (cmd === 'rate') {
    const r = await fetch('https://api.github.com/rate_limit', { headers: headers() });
    const j = await r.json();
    const out = {};
    for (const k of Object.keys(j.resources || {})) {
      out[k] = { remaining: j.resources[k].remaining, limit: j.resources[k].limit };
    }
    return { authenticated: Boolean(TOKEN), limits: out };
  }

  // ---- search repositories (rate-limited: serialise + cache)
  if (cmd === 'search-repos') {
    const q = a._.join(' ');
    if (!q) throw new Error('query required');
    let query = q;
    if (a['min-stars']) query += ' stars:>=' + a['min-stars'];
    const per = Math.min(Number(a.limit || 20), 50);
    const sort = a.sort || 'stars';
    const url = `https://api.github.com/search/repositories?q=${encodeURIComponent(query)}&sort=${sort}&order=desc&per_page=${per}`;
    const data = await withLock(() => ghFetch(url));
    return {
      query,
      total_count: data.total_count,
      items: (data.items || []).map(slimRepo),
    };
  }

  // ---- one repo's metadata
  if (cmd === 'repo') {
    const name = a._[0];
    if (!name || !name.includes('/')) throw new Error('owner/name required');
    const d = await withLock(() => ghFetch('https://api.github.com/repos/' + name));
    return slimRepo(d);
  }

  // ---- README text (raw host is not API-rate-limited)
  if (cmd === 'readme') {
    const name = a._[0];
    if (!name || !name.includes('/')) throw new Error('owner/repo[/sub/path] required');
    // support owner/repo and owner/repo/sub/path (e.g. monorepo recipe folders)
    const segs = name.split('/').filter(Boolean);
    const base = segs[0] + '/' + segs[1];
    const sub = segs.slice(2).join('/');
    const branches = ['main', 'master'];
    const files = ['README.md', 'readme.md', 'README.rst'];
    for (const b of branches) {
      for (const f of files) {
        const filePath = sub ? sub + '/' + f : f;
        const url = `https://raw.githubusercontent.com/${base}/${b}/${filePath}`;
        const k = 'raw_' + key(url);
        const hit = cacheGet(k);
        if (hit) return { repo: name, url, text: typeof hit === 'string' ? hit : hit.text };
        try {
          const res = await fetch(url, { headers: { 'user-agent': 'research' }, signal: AbortSignal.timeout(30000) });
          if (res.ok) {
            let t = await res.text();
            cacheSet(k, t);
            const max = Number(a.max || 12000);
            return { repo: name, url, truncated: t.length > max, text: t.slice(0, max) };
          }
        } catch {}
        await sleep(150);
      }
    }
    return { repo: name, error: 'no_readme_found' };
  }

  // ---- arbitrary web page as text (not GitHub rate limited)
  if (cmd === 'web') {
    const url = a._[0];
    if (!url) throw new Error('url required');
    const k = 'web_' + key(url);
    const hit = cacheGet(k);
    if (hit) return { url, cached: true, text: hit };
    const res = await fetch(url, {
      headers: { 'user-agent': 'Mozilla/5.0 (compatible; research)' },
      signal: AbortSignal.timeout(40000),
      redirect: 'follow',
    });
    const raw = await res.text();
    const text = stripHtml(raw);
    const max = Number(a.max || 8000);
    cacheSet(k, text);
    return { url, status: res.status, bytes: raw.length, truncated: text.length > max, text: text.slice(0, max) };
  }

  // ---- Hacker News (free, unlimited): real-world signal of what people use
  if (cmd === 'hn') {
    const q = a._.join(' ');
    if (!q) throw new Error('query required');
    const url = `https://hn.algolia.com/api/v1/search?query=${encodeURIComponent(q)}&hitsPerPage=${Number(a.limit || 10)}`;
    const k = 'hn_' + key(url);
    const hit = cacheGet(k);
    if (hit) return hit;
    const res = await fetch(url, { headers: { 'user-agent': 'research' }, signal: AbortSignal.timeout(30000) });
    const j = await res.json();
    const out = {
      query: q,
      hits: (j.hits || []).map((h) => ({
        title: h.title || h.story_title,
        points: h.points,
        comments: h.num_comments,
        date: (h.created_at || '').slice(0, 10),
        url: h.url || h.story_url,
        objectID: h.objectID,
      })),
    };
    cacheSet(k, out);
    return out;
  }

  // ---- batch topic sweep: run many queries, dedupe, rank by popularity.
  // Mind the 30 searches/minute limit, so queries are paced.
  if (cmd === 'sweep') {
    const raw = a.queries || a._.join(' ');
    if (!raw) throw new Error('queries required, separated by ;');
    const queries = raw.split(';').map((s) => s.trim()).filter(Boolean);
    const minStars = Number(a['min-stars'] || 0);
    const per = Math.min(Number(a.per || 10), 30);
    const gap = Number(a.gap || 2500);
    // newest-first unless asked otherwise: recent + popular is the interesting cut
    const sort = a.sort || 'stars';
    const seen = new Map();
    const failed = [];
    for (let i = 0; i < queries.length; i++) {
      let q = queries[i];
      if (minStars) q += ' stars:>=' + minStars;
      const url = `https://api.github.com/search/repositories?q=${encodeURIComponent(q)}&sort=${sort}&order=desc&per_page=${per}`;
      let data;
      try {
        data = await withLock(() => ghFetch(url));
      } catch (e) {
        failed.push({ query: q, error: String(e.message || e) });
        continue;
      }
      for (const it of data.items || []) {
        const prev = seen.get(it.full_name);
        if (prev) prev.found_by.add(queries[i]);
        else {
          seen.set(it.full_name, {
            name: it.full_name,
            stars: it.stargazers_count || 0,
            forks: it.forks_count || 0,
            pushed: (it.pushed_at || '').slice(0, 10),
            lang: it.language,
            desc: (it.description || '').replace(/\s+/g, ' ').slice(0, 115),
            found_by: new Set([queries[i]]),
          });
        }
      }
      if (i < queries.length - 1) await sleep(gap);
    }
    const rows = [...seen.values()].sort((x, y) => y.stars - x.stars);
    const lines = rows.map(
      (r) =>
        r.stars + '\t' + r.forks + '\t' + r.pushed + '\t' + r.name + '\t' + (r.lang || '-') + '\t' + r.desc
    );
    return {
      queries: queries.length,
      failed,
      unique: rows.length,
      table: lines.join('\n'),
    };
  }

  throw new Error('unknown command: ' + cmd);
}

main()
  .then((r) => {
    // sweep returns a pre-formatted block of TSV rows
    if (r && typeof r.table === 'string') {
      if (r.failed && r.failed.length) console.error('FAILED QUERIES: ' + JSON.stringify(r.failed));
      console.log('# queries=' + r.queries + ' unique=' + r.unique);
      console.log(r.table);
      return;
    }
    console.log(JSON.stringify(r, null, 2));
  })
  .catch((e) => { console.log(JSON.stringify({ error: String(e.message || e) }, null, 2)); process.exit(1); });
