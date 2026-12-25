#!/usr/bin/env node
// Originalmente do repositório Help--IA. Aqui ganha uma função a mais: cruzar o que está
// PARADO com o índice da Alexandria, mostrando a cor de risco do Atalaia quando encontrar
// um item parecido. É busca por texto, não garantia de que é o mesmo projeto: confira
// sempre pelo código antes de confiar ("python3 porteiro.py consultar <codigo>").
// Lista MCPs, plugins e skills do Claude Code e mostra quais aparecem no histórico.
// Só lê arquivos locais. Não chama IA, não usa rede e não altera nada.
// Uso: node enxugar.mjs [--dias 30] [pasta-do-projeto]
import { readFileSync, readdirSync, existsSync, statSync, createReadStream } from "node:fs";
import { join, resolve } from "node:path";
import { homedir } from "node:os";
import { createInterface } from "node:readline";

const args = process.argv.slice(2);
const i = args.indexOf("--dias");
const dias = i >= 0 ? Number(args.splice(i, 2)[1]) : 30;
if (!(dias > 0)) { console.error("Use: --dias <número maior que zero>"); process.exit(1); }
const projeto = resolve(args[0] ?? ".");
const base = process.env.CLAUDE_CONFIG_DIR ?? join(homedir(), ".claude");
const corte = Date.now() - dias * 864e5;

const avisos = [];

// ---------- Índice da Alexandria (opcional: só funciona rodando dentro do repositório) ----------
const catalogo = [];
try {
  const csv = readFileSync(join(import.meta.dirname, "..", "..", "indice.csv"), "utf8");
  const linhas = csv.split("\n").slice(1);
  for (const linha of linhas) {
    const col = linha.split(","); // campos do índice não têm vírgula interna
    if (col.length >= 3 && col[0]) catalogo.push({ codigo: col[0], titulo: col[1], categoria: col[2] });
  }
} catch { /* fora do repositório da Alexandria, ou arquivo ausente: segue sem cruzar */ }

function corDoCatalogo(nome) {
  const alvo = nome.toLowerCase();
  const achado = catalogo.find((x) => x.titulo.toLowerCase().includes(alvo) || alvo.includes(x.titulo.toLowerCase().split("/").pop()));
  return achado ? `  [parece com ${achado.codigo} (${achado.categoria}) no catálogo da Alexandria — confira: python3 porteiro.py consultar ${achado.codigo}]` : "";
}
function json(p) {
  if (!existsSync(p)) return {};
  try { return JSON.parse(readFileSync(p, "utf8")); }
  catch { avisos.push(`Não consegui ler ${p}`); return {}; }
}
function pastas(p) {
  try { return readdirSync(p).filter((n) => statSync(join(p, n)).isDirectory()); }
  catch { return []; }
}
const skillsEm = (p) => pastas(p).filter((n) => existsSync(join(p, n, "SKILL.md")));
// O Claude Code troca caracteres especiais por "_" nos nomes das ferramentas MCP
const limpo = (s) => s.replace(/[^A-Za-z0-9_-]/g, "_");

// ---------- O que está instalado ----------
const mcps = new Set(), skills = new Set(), plugins = new Map();
const global = json(process.env.CLAUDE_CONFIG_DIR ? join(base, ".claude.json") : join(homedir(), ".claude.json"));
for (const n of Object.keys(global.mcpServers ?? {})) mcps.add(n);
for (const p of Object.values(global.projects ?? {}))
  for (const n of Object.keys(p.mcpServers ?? {})) mcps.add(n);
for (const n of Object.keys(json(join(projeto, ".mcp.json")).mcpServers ?? {})) mcps.add(n);
for (const d of [join(base, "skills"), join(projeto, ".claude", "skills")])
  for (const n of skillsEm(d)) skills.add(n);

const desligados = {};
for (const f of [join(base, "settings.json"), join(projeto, ".claude", "settings.json"), join(projeto, ".claude", "settings.local.json")])
  Object.assign(desligados, json(f).enabledPlugins);
for (const [id, instalacoes] of Object.entries(json(join(base, "plugins", "installed_plugins.json")).plugins ?? {})) {
  if (desligados[id] === false) continue;
  const nome = id.split("@")[0];
  const pasta = [instalacoes].flat()[0]?.installPath;
  const temHooks = !!pasta && (existsSync(join(pasta, "hooks")) || !!json(join(pasta, ".claude-plugin", "plugin.json")).hooks);
  plugins.set(nome, { temHooks });
}

// ---------- O que foi usado ----------
const usoMcp = new Map(), usoSkill = new Map(), usoPlugin = new Map();
const soma = (m, k) => m.set(k, (m.get(k) ?? 0) + 1);
function usouNome(nome) {
  soma(usoSkill, nome);
  if (nome.includes(":")) soma(usoPlugin, nome.split(":")[0]);
}
function usouFerramenta(b) {
  if (b.name.startsWith("mcp__")) {
    const servidor = b.name.slice(5).split("__")[0];
    soma(usoMcp, servidor);
    const p = [...plugins.keys()].find((n) => servidor.startsWith(`plugin_${limpo(n)}_`));
    if (p) soma(usoPlugin, p);
  } else if (b.name === "Skill" && b.input?.skill) usouNome(String(b.input.skill));
  else if ((b.name === "Agent" || b.name === "Task") && String(b.input?.subagent_type).includes(":"))
    soma(usoPlugin, String(b.input.subagent_type).split(":")[0]);
}

function arquivos(dir) {
  let saida = [];
  let itens = [];
  try { itens = readdirSync(dir, { withFileTypes: true }); } catch { return saida; }
  for (const e of itens) {
    const p = join(dir, e.name);
    if (e.isDirectory()) saida = saida.concat(arquivos(p));
    else if (e.name.endsWith(".jsonl") && statSync(p).mtimeMs >= corte) saida.push(p);
  }
  return saida;
}

const historico = arquivos(join(base, "projects"));
const vistos = new Set();
for (const f of historico) {
  for await (const linha of createInterface({ input: createReadStream(f), crlfDelay: Infinity })) {
    let d;
    try { d = JSON.parse(linha); } catch { continue; }
    if (d.timestamp && Date.parse(d.timestamp) < corte) continue;
    const c = d.message?.content;
    if (d.type === "assistant" && Array.isArray(c)) {
      for (const b of c) if (b.type === "tool_use" && !vistos.has(b.id)) { vistos.add(b.id); usouFerramenta(b); }
    } else if (d.type === "user") {
      // comandos digitados com barra, como /nome ou /plugin:nome
      const texto = typeof c === "string" ? c : "";
      const m = texto.match(/^\s*<command-(?:name|message)>\/?([\w:-]+)</);
      if (m) usouNome(m[1]);
    }
  }
}

// ---------- Relatório ----------
function secao(titulo, linhas) {
  console.log(`\n## ${titulo} (${linhas.length} instalados)`);
  if (!linhas.length) return console.log("nenhum encontrado");
  for (const [nome, usos, nota] of linhas.sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0])))
    console.log(`${usos ? "usado " : "PARADO"}  ${String(usos).padStart(4)}x  ${nome}${nota ?? ""}${!usos && catalogo.length ? corDoCatalogo(nome) : ""}`);
}
console.log(`Período: ${dias} dias | ${historico.length} arquivos de histórico | projeto: ${projeto}`);
if (!historico.length) console.log("\nSEM HISTÓRICO: nada abaixo permite concluir que algo está sem uso.");
secao("MCPs", [...mcps].map((n) => [n, usoMcp.get(limpo(n)) ?? 0]));
secao("Plugins", [...plugins].map(([n, p]) => [n, usoPlugin.get(n) ?? 0, p.temHooks ? "  (tem hooks: agem sozinhos, não dá para medir)" : ""]));
secao("Skills próprias", [...skills].map((n) => [n, usoSkill.get(n) ?? 0]));

const fora = [...usoMcp].filter(([s]) => ![...mcps].some((n) => limpo(n) === s));
if (fora.length) {
  console.log("\n## MCPs usados que vêm de fora destes arquivos (conectores ou plugins)");
  for (const [s, n] of fora.sort((a, b) => b[1] - a[1])) console.log(`${String(n).padStart(6)}x  ${s}`);
}
for (const a of avisos) console.log(`\nAVISO: ${a}`);
console.log("\nPARADO = sem uso no histórico lido. Confirme antes de desligar. Conectores do claude.ai sem uso não aparecem aqui.");
