"""Gera alexandria.html: a biblioteca inteira em um arquivo, sem servidor."""
import json

import explica
import porteiro
from conferir import campo


def simples(pareceres):
    """Cada risco vira [peso, o que significa, arquivo, o que fazer]."""
    saida = []
    for p in pareceres:
        riscos = []
        for sev, desc, onde in p["riscos"]:
            oque, fazer = explica.explicar(desc)
            if explica.nota(desc):
                oque += " (%s)" % explica.nota(desc)
            riscos.append([sev, oque, onde, fazer])
        saida.append({**{k: p[k] for k in ("commit", "data", "veredito", "revisao", "cobertura", "fora") if k in p}, "riscos": riscos})
    return saida


def dados():
    itens = []
    for t in porteiro.fichas():
        codigo = campo(t, "CODEX")
        faz = t.split("## O que faz\n\n", 1)[-1].split("\n", 1)[0]
        itens.append({"c": codigo, "n": t.split("\n", 1)[0][2:], "t": campo(t, "Categoria"),
                      "l": campo(t, "Link"), "d": faz, "e": int(campo(t, "Estrelas") or 0),
                      "o": porteiro.destaque(campo(t, "Link")), "x": porteiro.externa(codigo), "p": simples(porteiro.historico(codigo)[-2:])})
    return sorted(itens, key=lambda i: (not i["o"], -i["e"], i["c"]))


MODELO = """<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Alexandria, a Grande Biblioteca</title>
<style>
:root{--bg:#faf9f6;--card:#fff;--tx:#1d1c1a;--sub:#6b6862;--bd:#e6e3dc;--ac:#8a5a14;color-scheme:light dark}
@media(prefers-color-scheme:dark){:root{--bg:#151412;--card:#1e1d1a;--tx:#eeece7;--sub:#a19d94;--bd:#33312c;--ac:#e0b062}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--tx);font:16px/1.5 system-ui,sans-serif}
main{max-width:760px;margin:0 auto;padding:40px 16px}
h1{font:600 2rem/1.2 Georgia,serif;text-align:center;margin:0}
.sub{color:var(--sub);text-align:center;margin:6px 0 28px}
input{width:100%;font:inherit;padding:14px 16px;border:1px solid var(--bd);border-radius:12px;background:var(--card);color:var(--tx)}
input:focus,button:focus-visible,summary:focus-visible{outline:2px solid var(--ac)}
nav{display:flex;flex-wrap:wrap;gap:8px;margin:14px 0}
button{font:inherit;padding:6px 14px;border:1px solid var(--bd);border-radius:999px;background:var(--card);color:var(--tx);cursor:pointer}
button[aria-pressed=true]{background:var(--ac);border-color:var(--ac);color:var(--bg)}
details{background:var(--card);border:1px solid var(--bd);border-radius:12px;margin:8px 0;padding:12px 16px}
summary{cursor:pointer;list-style:none;overflow-wrap:anywhere}
summary b{margin-right:8px}
small,.meta{color:var(--sub);font-size:.85rem}
p{margin:6px 0;overflow-wrap:anywhere}
ul{padding-left:18px;overflow-wrap:anywhere}
a{color:var(--ac)}
#mais{display:block;margin:20px auto}
</style></head><body><main>
<h1>Alexandria, a Grande Biblioteca</h1>
<p class="sub">Plugins, skills, agentes e MCPs: o que fazem e qual o risco</p>
<p class="meta">Os alertas são automáticos, por regras, e podem estar errados. Não são acusação contra nenhum projeto: confira no código antes de decidir.</p>
<input id="q" type="search" placeholder="O que você procura?" aria-label="Buscar" autofocus>
<nav id="tipos" aria-label="Tipo"></nav>
<p class="meta" id="total" aria-live="polite"></p>
<div id="lista"></div>
<button id="mais">Mostrar mais</button>
<p class="meta">🟢 nenhum risco encontrado pelas regras · 🟡 confira antes de instalar · 🔴 alerta a confirmar · 🔵 ainda não examinado</p>
<p class="meta">★ indica quem publicou, não que o item seja isento de risco. O parecer vale só para a versão examinada. Verde não é garantia de segurança.</p>
</main>
<script>
const D=__DADOS__;
const SELO={VERDE:"🟢 Nenhum risco encontrado pelas regras",AMARELO:"🟡 Confira antes de instalar",VERMELHO:"🔴 Alerta vermelho (a confirmar)"};
const CLASSE={real:"risco real",falso_alarme:"provável falso alarme",duvida:"dúvida"};
const ICONE={VERDE:"🟢",AMARELO:"🟡",VERMELHO:"🔴 a confirmar"};
const limpa=s=>s.toLowerCase().normalize("NFD").replace(/\\p{M}/gu,"");
D.forEach(i=>i.b=limpa(i.n+" "+i.d+" "+i.c));
let tipo="Todos",max=40;
const $=id=>document.getElementById(id);
function el(tag,texto,classe){const e=document.createElement(tag);if(texto)e.textContent=texto;if(classe)e.className=classe;return e}
function cartao(i){
  const d=el("details"),s=el("summary"),p=i.p[i.p.length-1];
  s.append(el("b",i.n),el("small",(i.o?"★ Oficial "+i.o+" · ":"")+i.t+" · "+(p?ICONE[p.veredito]:"🔵 ainda não examinado")),el("p",i.d));
  d.append(s);
  if(p){
    d.append(el("p",SELO[p.veredito]),el("p","Versão "+p.commit.slice(0,7)+", examinada em "+p.data,"meta"));
    if(p.cobertura){
      const f=el("ul");
      Object.entries(p.fora||{}).sort((a,b)=>b[1][0]-a[1][0]).forEach(([m,[n,ex]])=>{const li=el("li",m+": "+n);li.append(el("p","Ex.: "+ex.join(", "),"meta"));f.append(li)});
      d.append(el("p","Exame parcial: "+p.cobertura[0]+" de "+p.cobertura[1]+" arquivos lidos. Não lidos:"),f);
    }
    if(i.p.length>1)d.append(el("p","Antes: "+i.p[0].veredito+" em "+i.p[0].data+". Agora: "+p.veredito+".","meta"));
    [["alto","Riscos altos"],["medio","Pontos de atenção"]].forEach(([nivel,titulo])=>{
      const r=p.riscos.filter(x=>x[0]==nivel);
      if(!r.length)return;
      const u=el("ul");
      r.slice(0,5).forEach(x=>{const li=el("li",x[1]);li.append(el("p","O que fazer: "+x[3],"meta"),el("p",x[2],"meta"));u.append(li)});
      d.append(el("p",titulo+" ("+r.length+")"),u);
      if(r.length>5)d.append(el("p","E mais "+(r.length-5)+".","meta"));
    });
    if(p.revisao){
      const v=el("ul");
      p.revisao.alertas.forEach(a=>v.append(el("li",a.tipo+": "+CLASSE[a.classe]+". "+a.motivo)));
      d.append(el("p","Revisão por IA (apoio, não muda o veredito)"),v);
    }
  }else d.append(el("p","Ainda não examinado. Não há parecer de risco.","meta"));
  if(i.x){
    const x=i.x,u=el("ul");
    d.append(el("p","Outra análise ("+x.por+"): "+x.veredito),el("p","Apoio, não muda o parecer do Atalaia. Versão "+x.commit.slice(0,7)+". Provas conferidas: "+x.conferencia.confere+" de "+x.conferencia.total+".","meta"));
    if(p&&p.commit!=x.commit)d.append(el("p","Feita em outra versão do projeto.","meta"));
    x.riscos.slice(0,5).forEach(r=>{const li=el("li",r[1]);li.append(el("p",r[2],"meta"));u.append(li)});
    d.append(u);
  }
  if(i.l.startsWith("https://github.com/")){const a=el("a","Abrir no GitHub");a.href=i.l;a.target="_blank";a.rel="noopener noreferrer";d.append(a)}
  d.append(el("p",i.c,"meta"));
  return d;
}
function mostrar(){
  const termos=limpa($("q").value).split(/\\s+/).filter(Boolean);
  const r=D.filter(i=>(tipo=="Todos"||(tipo=="★ Anthropic e OpenAI"?i.o:i.t==tipo))&&termos.every(t=>i.b.includes(t)));
  $("lista").replaceChildren(...r.slice(0,max).map(cartao));
  $("total").textContent=r.length?r.length.toLocaleString("pt-BR")+(r.length==1?" item":" itens"):"Nada encontrado. Tente outra palavra.";
  $("mais").hidden=r.length<=max;
}
["Todos","★ Anthropic e OpenAI","Plugin","MCP","Skill","Agente"].forEach(t=>{
  const b=el("button",t);b.setAttribute("aria-pressed",t==tipo);
  b.onclick=()=>{tipo=t;max=40;[...$("tipos").children].forEach(c=>c.setAttribute("aria-pressed",c==b));mostrar()};
  $("tipos").append(b);
});
let espera;
$("q").oninput=()=>{clearTimeout(espera);espera=setTimeout(()=>{max=40;mostrar()},150)};
$("mais").onclick=()=>{max+=40;mostrar()};
mostrar();
</script></body></html>
"""


if __name__ == "__main__":
    itens = dados()
    bruto = json.dumps(itens, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    (porteiro.RAIZ / "alexandria.html").write_text(MODELO.replace("__DADOS__", bruto), encoding="utf-8")
    print("%d itens em alexandria.html" % len(itens))
