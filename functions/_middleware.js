// Users come from the USERS secret, as: email password, email password
const enc = new TextEncoder();
async function sign(key, msg) {
  const k = await crypto.subtle.importKey('raw', enc.encode(key), {name: 'HMAC', hash: 'SHA-256'}, false, ['sign']);
  return [...new Uint8Array(await crypto.subtle.sign('HMAC', k, enc.encode(msg)))].map(b => b.toString(16).padStart(2, '0')).join('');
}
function users(env) {
  return new Map((env.USERS || '').split(/[\n,]/).map(l => l.trim().split(/\s+/))
    .filter(p => p.length === 2 && p[1].length >= 10).map(([e, p]) => [e.toLowerCase(), p]));
}
const page = (msg = '') => new Response(`<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Sign in</title>
<style>:root{color-scheme:dark}body{margin:0;background:#0d1b14;color:#e8f1eb;font:16px system-ui;display:grid;place-items:center;min-height:100vh}
form{width:min(340px,90vw)}input,button{box-sizing:border-box;width:100%;padding:13px;margin:6px 0;border-radius:6px;border:1px solid #8b9a91;font:inherit}button{background:#3fae6d;color:#06130c;border:0}</style>
<form method="post" action="/login"><h1>Match Odds Lab</h1><p>${msg}</p><input name="email" type="email" placeholder="Email" autocomplete="username" required><input name="password" type="password" placeholder="Password" autocomplete="current-password" required><button>Sign in</button></form>`,
  {status: 401, headers: {'content-type': 'text/html;charset=utf-8', 'cache-control': 'no-store'}});
const go = cookie => new Response(null, {status: 303, headers: {location: '/', 'set-cookie': `s=${cookie}; Path=/; HttpOnly; Secure; SameSite=Lax`}});

export async function onRequest({request, env, next}) {
  const list = users(env), path = new URL(request.url).pathname;
  if (path === '/login' && request.method === 'POST') {
    const f = await request.formData(), email = String(f.get('email')).trim().toLowerCase(), pass = list.get(email);
    if (!pass || pass !== f.get('password')) {
      await new Promise(r => setTimeout(r, 1000));
      return page('Wrong email or password.');
    }
    const exp = Date.now() + 7 * 864e5;
    return go(`${encodeURIComponent(email)}|${exp}|${await sign(pass, email + '|' + exp)}; Max-Age=604800`);
  }
  if (path === '/logout') return go('; Max-Age=0');
  const c = (request.headers.get('cookie') || '').match(/(?:^|; )s=([^;]+)/);
  if (c) {
    const [e, exp, mac] = c[1].split('|');
    const email = decodeURIComponent(e), pass = list.get(email);
    if (pass && Number(exp) > Date.now() && mac === await sign(pass, email + '|' + exp)) return next();
  }
  return page();
}
