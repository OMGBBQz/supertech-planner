// Usage: node build.mjs <input.html> <password> [out=index.html]
import { readFileSync, writeFileSync } from "node:fs";
import { webcrypto as c } from "node:crypto";
const [,, inp, pw, out = "index.html"] = process.argv;
const html = readFileSync(inp);
const enc = new TextEncoder();
const salt = c.getRandomValues(new Uint8Array(16)), iv = c.getRandomValues(new Uint8Array(12));
const ITER = 600000;
const base = await c.subtle.importKey("raw", enc.encode(pw), "PBKDF2", false, ["deriveKey"]);
const key = await c.subtle.deriveKey({name:"PBKDF2", salt, iterations: ITER, hash:"SHA-256"}, base, {name:"AES-GCM", length:256}, false, ["encrypt"]);
const ct = new Uint8Array(await c.subtle.encrypt({name:"AES-GCM", iv}, key, html));
const blob = Buffer.concat([salt, iv, ct]).toString("base64");
const page = `<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow"><title>Super Tech Planner</title>
<style>:root{color-scheme:light dark}body{margin:0;min-height:100vh;display:grid;place-items:center;font:16px system-ui,sans-serif;background:#10141a;color:#e8ecf1}
form{display:grid;gap:12px;width:min(320px,calc(100vw - 32px))}h1{font-size:20px;margin:0}input,button{font:inherit;padding:10px 12px;border-radius:8px;border:1px solid #3a4452;background:#1a212b;color:inherit}button{background:#3b82f6;border-color:#3b82f6;color:#fff;cursor:pointer}#m{min-height:1.2em;color:#f87171;font-size:14px}</style></head>
<body><form id="f"><h1>Super Tech Planner</h1><input id="p" type="password" placeholder="Password" autocomplete="current-password" autofocus><button>Unlock</button><div id="m"></div></form>
<script>
const B="${blob}",IT=${ITER};
const b=s=>Uint8Array.from(atob(s),x=>x.charCodeAt(0));
document.getElementById("f").addEventListener("submit",async e=>{e.preventDefault();const m=document.getElementById("m");m.textContent="";
try{const d=b(B),s=d.slice(0,16),iv=d.slice(16,28),ct=d.slice(28);
const k0=await crypto.subtle.importKey("raw",new TextEncoder().encode(document.getElementById("p").value),"PBKDF2",false,["deriveKey"]);
const k=await crypto.subtle.deriveKey({name:"PBKDF2",salt:s,iterations:IT,hash:"SHA-256"},k0,{name:"AES-GCM",length:256},false,["decrypt"]);
const h=new TextDecoder().decode(await crypto.subtle.decrypt({name:"AES-GCM",iv},k,ct));
document.open();document.write(h);document.close();}catch(x){m.textContent="Wrong password.";}});
</script></body></html>`;
writeFileSync(out, page);
console.log("wrote", out, page.length, "bytes");
