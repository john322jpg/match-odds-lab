// Admin: the first 'email password' in the USERS secret. Other users are added at /admin (KV binding DB).
const enc = new TextEncoder();
async function sign(key, msg) {
  const k = await crypto.subtle.importKey('raw', enc.encode(key), {name: 'HMAC', hash: 'SHA-256'}, false, ['sign']);
  return [...new Uint8Array(await crypto.subtle.sign('HMAC', k, enc.encode(msg)))].map(b => b.toString(16).padStart(2, '0')).join('');
}
function users(env) {
  return new Map((env.USERS || '').split(/[\n,]/).map(l => l.trim().split(/\s+/))
    .filter(p => p.length === 2 && p[1].length >= 10).map(([e, p]) => [e.toLowerCase(), p]));
}
const sha = async t => [...new Uint8Array(await crypto.subtle.digest('SHA-256', enc.encode(t)))].map(b => b.toString(16).padStart(2, '0')).join('');
const html = (body, status = 200) => new Response(`<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Sign in</title>
<style>:root{color-scheme:dark}body{margin:0;background:#0d1b14;color:#e8f1eb;font:16px system-ui;display:grid;place-items:center;min-height:100vh}
form{width:min(340px,90vw)}input,button{box-sizing:border-box;width:100%;padding:13px;margin:6px 0;border-radius:6px;border:1px solid #8b9a91;font:inherit}button{background:#3fae6d;color:#06130c;border:0}</style>
${body}`,
  {status, headers: {'content-type': 'text/html;charset=utf-8', 'cache-control': 'no-store'}});
const page = (msg = '') => html(`<form method="post" action="/login"><h1>Match Odds Lab</h1><p>${msg}</p><input name="email" type="email" placeholder="Email" autocomplete="username" required><input name="password" type="password" placeholder="Password" autocomplete="current-password" required><button>Sign in</button></form>`, 401);

async function admin(request, env, me) {
  if (!env.DB) return html('<p>Add the KV binding named DB, then redeploy.</p>');
  let msg = '';
  if (request.method === 'POST') {
    const f = await request.formData(), email = String(f.get('email')).trim().toLowerCase();
    if (!/^[a-z0-9._+-]+@[a-z0-9.-]+$/.test(email) || email === me) msg = 'Enter another person\u2019s valid email.';
    else if (f.get('do') === 'remove') { await env.DB.delete(email); msg = `Removed ${email}.`; }
    else {
      const pass = [...crypto.getRandomValues(new Uint8Array(8))].map(b => b.toString(16).padStart(2, '0')).join('');
      await env.DB.put(email, await sha(pass));
      msg = `Access given to ${email}.<br>Password (shown only once): <b>${pass}</b>`;
    }
  }
  const {keys} = await env.DB.list();
  return html(`<main style="width:min(340px,90vw)"><h1>Admin</h1><p>${msg}</p>
<form method="post" style="width:auto"><input name="email" type="email" placeholder="Their email" required><button>Give access</button></form>
${keys.map(k => `<form method="post" style="width:auto"><p>${k.name}</p><input type="hidden" name="email" value="${k.name}"><button name="do" value="remove">Remove</button></form>`).join('')}
<p><a href="/" style="color:inherit">Back to predictions</a></p></main>`);
}
const go = cookie => new Response(null, {status: 303, headers: {location: '/', 'set-cookie': `s=${cookie}; Path=/; HttpOnly; Secure; SameSite=Lax`}});

export async function onRequest({request, env, next}) {
  const list = users(env), me = [...list.keys()][0], path = new URL(request.url).pathname;
  // key = what signs this person's session; null if they have no access
  const keyFor = async email => list.get(email) || (env.DB ? await env.DB.get(email) : null);
  if (path === '/login' && request.method === 'POST') {
    const f = await request.formData(), email = String(f.get('email')).trim().toLowerCase(), typed = String(f.get('password')).trim();
    const key = await keyFor(email);
    if (!key || key !== (list.has(email) ? typed : await sha(typed))) {
      await new Promise(r => setTimeout(r, 1000));
      return page('Wrong email or password.');
    }
    const exp = Date.now() + 7 * 864e5;
    return go(`${encodeURIComponent(email)}|${exp}|${await sign(key, email + '|' + exp)}; Max-Age=604800`);
  }
  if (path === '/logout') return go('; Max-Age=0');
  const c = (request.headers.get('cookie') || '').match(/(?:^|; )s=([^;]+)/);
  if (c) {
    const [e, exp, mac] = c[1].split('|');
    const email = decodeURIComponent(e), key = await keyFor(email);
    if (key && Number(exp) > Date.now() && mac === await sign(key, email + '|' + exp)) {
      if (path !== '/admin') return next();
      return email === me ? admin(request, env, me) : new Response('Admin only', {status: 403});
    }
  }
  return page();
}
