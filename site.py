"""Gera o site, sem servidor. Uso: python3 site.py [pasta]

pasta/index.html       lista leve; os detalhes são baixados só quando a pessoa abre um item
pasta/detalhes/*.json  parecer de cada item
pasta/alexandria.html  a biblioteca inteira em um arquivo, para baixar e abrir sem internet
"""
import json
import sys
from pathlib import Path

import explica
import porteiro
from conferir import campo


def simples(pareceres):
    """Cada risco vira [peso, significado, arquivo, o que fazer, meaning, what to do]."""
    saida = []
    for p in pareceres:
        riscos = []
        for sev, desc, onde in p["riscos"]:
            oque, fazer = explica.explicar(desc)
            if explica.nota(desc):
                oque += " (%s)" % explica.nota(desc)
            en, fazer_en = explica.explicar(desc, ingles=True)
            if explica.nota(desc):
                en += " (%s)" % explica.nota_ingles(desc)
            riscos.append([sev, oque, onde, fazer, en, fazer_en])
        saida.append({**{k: p[k] for k in ("commit", "data", "veredito", "revisao", "cobertura", "fora", "leitura") if k in p}, "riscos": riscos})
    return saida


def original(ficha):
    """Descrição em inglês, quando a ficha tem as duas."""
    partes = ficha.split("## Descrição original\n\n", 1)
    return partes[1].split("\n", 1)[0] if len(partes) == 2 else ""


def dados():
    itens = []
    for t in porteiro.fichas():
        codigo = campo(t, "CODEX")
        faz = t.split("## O que faz\n\n", 1)[-1].split("\n", 1)[0]
        itens.append({"c": codigo, "n": t.split("\n", 1)[0][2:], "t": campo(t, "Categoria"),
                      "l": campo(t, "Link"), "d": faz, "de": original(t) or faz, "e": int(campo(t, "Estrelas") or 0),
                      "o": porteiro.destaque(campo(t, "Link")), "x": porteiro.externa(codigo), "p": simples(porteiro.historico(codigo)[-2:])})
    return sorted(itens, key=lambda i: (not i["o"], i["n"].lower(), i["c"]))


MODELO = """<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Alexandria, a Grande Biblioteca do GitHub</title>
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
#idioma{display:flex;justify-content:flex-end;gap:6px;margin-bottom:12px}
#idioma button{padding:2px 12px}
</style></head><body><main>
<div id="idioma" role="group" aria-label="Idioma / Language"></div>
<h1 id="titulo"></h1>
<p class="sub" id="sub"></p>
<p class="meta" id="aviso"></p>
<input id="q" type="search" autofocus>
<nav id="tipos" aria-label="Tipo"></nav>
<p class="meta" id="total" aria-live="polite"></p>
<div id="lista"></div>
<button id="mais"></button>
<p class="meta" id="legenda"></p>
<p class="meta" id="nota"></p>
<p class="meta" id="regras"></p>
</main>
<script>
const D=__DADOS__;
const TEXTO={pt:{loc:"pt-BR",titulo:"Alexandria, a Grande Biblioteca do GitHub",sub:"Plugins, skills, agentes e MCPs: o que fazem e qual o risco",
 aviso:"Os alertas são automáticos, por regras, e podem estar errados. Não são acusação contra nenhum projeto: confira no código antes de decidir.",
 busca:"O que você procura?",comentar:"Comentar",gostei:"Gostei",comentario:"Comentário",naoIndico:"Não indico",voto:" (clique em Create para registrar)",ver:"Ver comentários",
 regras:"Os comentários são de responsabilidade de quem os escreve e não representam a opinião da Alexandria. Não publique ofensas nem acusações sem prova. Comentários que violem estas regras podem ser ocultados. Para denunciar ou contestar, abra uma solicitação no GitHub.",
 modelo:"Regras: sem ofensas; acusação só com prova. O comentário é de sua responsabilidade e é público.\\n\\nVocê usou?\\n\\nQual versão?\\n\\nO que viu?\\n\\nProva (link ou arquivo e linha):\\n",mais:"Mostrar mais",legenda:"🟢 nenhum risco encontrado pelas regras · 🟡 confira antes de instalar · 🔴 alerta a confirmar · 🔵 ainda não examinado",
 nota:"★ indica quem publicou, não que o item seja isento de risco. O parecer vale só para a versão examinada. Verde não é garantia de segurança.",
 selo:{VERDE:"🟢 Nenhum risco encontrado pelas regras",AMARELO:"🟡 Confira antes de instalar",VERMELHO:"🔴 Alerta vermelho (a confirmar)"},
 icone:{VERDE:"🟢",AMARELO:"🟡",VERMELHO:"🔴 a confirmar"},nao:"🔵 ainda não examinado",semParecer:"Ainda não examinado. Não há parecer de risco.",
 oficial:"★ Oficial ",tipos:{},veredito:{},versao:(v,d)=>"Versão "+v+", examinada em "+d,parcial:(a,b)=>"Exame parcial: "+a+" de "+b+" arquivos lidos. Não lidos:",
 motivos:{},ex:"Ex.: ",antes:(a,d,b)=>"Antes: "+a+" em "+d+". Agora: "+b+".",alto:"Riscos altos",medio:"Pontos de atenção",fazer:"O que fazer: ",maisN:n=>"E mais "+n+".",
 revisao:"Revisão por IA (apoio, não muda o veredito)",olhar:"Onde olhar antes de instalar (achado automático, não é veredito)",leitor:{"instalação":"Instalação e download","dados":"Dados e permissões","ordens":"Ordens para a IA"},nenhum:"nada encontrado pelos padrões",varridos:(a,b,s)=>"Varridos "+a+" de "+b+" arquivos."+(s?" Há mais pontos além dos mostrados.":""),
 outraVersao:"Feita em outra versão do projeto.",abrir:"Abrir no GitHub",itens:["item","itens"],nada:"Nada encontrado. Tente outra palavra.",carregando:"Carregando o parecer...",falhou:"Não foi possível carregar. Feche e abra de novo."},
en:{loc:"en-US",titulo:"Alexandria, the Great GitHub Library",sub:"Plugins, skills, agents and MCPs: what they do and what the risk is",
 aviso:"Alerts are automatic, rule-based, and may be wrong. They are not an accusation against any project: check the code before deciding.",
 busca:"What are you looking for?",comentar:"Comment",gostei:"I like it",comentario:"Comment",naoIndico:"I don't recommend it",voto:" (click Create to record it)",ver:"See comments",
 regras:"Comments are the responsibility of their authors and do not represent the views of Alexandria. Do not post insults or accusations without evidence. Comments that break these rules may be hidden. To report or dispute, open a request on GitHub.",
 modelo:"Rules: no insults; accusations only with evidence. You are responsible for your comment and it is public.\\n\\nDid you use it?\\n\\nWhich version?\\n\\nWhat did you see?\\n\\nEvidence (link or file and line):\\n",mais:"Show more",legenda:"🟢 no risk found by the rules · 🟡 check before installing · 🔴 alert to be confirmed · 🔵 not examined yet",
 nota:"★ shows who published it, not that the item is free of risk. A report applies only to the version examined. Green is no guarantee of safety.",
 selo:{VERDE:"🟢 No risk found by the rules",AMARELO:"🟡 Check before installing",VERMELHO:"🔴 Red alert (to be confirmed)"},
 icone:{VERDE:"🟢",AMARELO:"🟡",VERMELHO:"🔴 to be confirmed"},nao:"🔵 not examined yet",semParecer:"Not examined yet. There is no risk report.",
 oficial:"★ Official ",tipos:{"Todos":"All","Agente":"Agent","Engenharia Reversa":"Reverse Engineering","★ Oficiais":"★ Official"},veredito:{VERDE:"GREEN",AMARELO:"YELLOW",VERMELHO:"RED"},
 versao:(v,d)=>"Version "+v+", examined on "+d,parcial:(a,b)=>"Partial exam: "+a+" of "+b+" files read. Not read:",
 motivos:{"código de terceiros":"third-party code","testes":"tests","documentação":"documentation","traduções":"translations","imagens, vídeos e fontes":"images, videos and fonts","dados e arquivos gerados":"data and generated files","passou do limite de leitura":"over the reading limit"},
 ex:"E.g.: ",antes:(a,d,b)=>"Before: "+a+" on "+d+". Now: "+b+".",alto:"High risks",medio:"Points of attention",fazer:"What to do: ",maisN:n=>"And "+n+" more.",
 revisao:"AI review (support only, does not change the verdict; in Portuguese)",olhar:"Where to look before installing (automatic finding, not a verdict)",leitor:{"instalação":"Install and download","dados":"Data and permissions","ordens":"Instructions to the AI"},nenhum:"nothing matched the patterns",varridos:(a,b,s)=>"Scanned "+a+" of "+b+" files."+(s?" There are more points than shown.":""),
 outraVersao:"Made on a different version of the project.",abrir:"Open on GitHub",itens:["item","items"],nada:"Nothing found. Try another word.",carregando:"Loading the report...",falhou:"Could not load. Close and open again."}};
let lingua="pt";
try{lingua=localStorage.getItem("lingua")||(navigator.language.toLowerCase().startsWith("pt")?"pt":"en")}catch(e){}
if(!TEXTO[lingua])lingua="pt";
let T=TEXTO[lingua];
const REPO="https://github.com/gazzire/Alexandria-Biblioteca";
const CLASSE={real:"risco real",falso_alarme:"provável falso alarme",duvida:"dúvida"};
const limpa=s=>s.toLowerCase().normalize("NFD").replace(/\\p{M}/gu,"");
D.forEach(i=>i.b=limpa(i.n+" "+i.d+" "+i.de+" "+i.c));
let tipo="Todos",max=40;
const $=id=>document.getElementById(id);
function el(tag,texto,classe){const e=document.createElement(tag);if(texto)e.textContent=texto;if(classe)e.className=classe;return e}
const conta={};
const novo=(titulo,corpo)=>REPO+"/issues/new?title="+encodeURIComponent(titulo)+"&body="+encodeURIComponent(corpo);
const lista=i=>REPO+"/issues?q="+encodeURIComponent('is:issue "'+i.c+'"');
const DESENHO={coracao:"M12 20s-7.5-4.6-9.2-9.1C1.6 7.6 3.6 4.5 7 4.5c2 0 3.7 1.1 5 3 1.3-1.9 3-3 5-3 3.4 0 5.4 3.1 4.2 6.4C19.500 15.400 12 20 12 20z",
  balao:"M4 5h16v11H10l-5 4v-4H4z",xis:"M6 6l12 12M18 6L6 18"};
function desenho(nome){
  const NS="http://www.w3.org/2000/svg",svg=document.createElementNS(NS,"svg"),p=document.createElementNS(NS,"path");
  Object.entries({viewBox:"0 0 24 24",width:18,height:18,fill:"none",stroke:"currentColor","stroke-width":1.6,"stroke-linecap":"round","stroke-linejoin":"round","aria-hidden":"true"}).forEach(([k,v])=>svg.setAttribute(k,v));
  p.setAttribute("d",DESENHO[nome]);svg.append(p);return svg;
}
function icones(i){
  const linha=el("p","","meta"),n=conta[i.c]||[0,0,0];
  [["coracao",T.gostei,n[0],novo("["+i.c+"] ❤️ "+T.gostei+": "+i.n,T.gostei+"."+T.voto)],
   ["balao",T.comentario,n[1],n[1]?lista(i):novo("["+i.c+"] "+i.n,T.modelo)],
   ["xis",T.naoIndico,n[2],novo("["+i.c+"] ❌ "+T.naoIndico+": "+i.n,T.modelo)]].forEach(([icone,nome,total,url])=>{
    const a=el("a");a.append(desenho(icone),el("span",total+""));a.href=url;a.target="_blank";a.rel="noopener noreferrer";a.title=nome;a.setAttribute("aria-label",nome+": "+total);
    a.style.cssText="margin-right:22px;display:inline-flex;align-items:center;gap:6px;padding:4px 0;color:var(--tx);text-decoration:none";a.onclick=e=>e.stopPropagation();linha.append(a);
  });
  return linha;
}
async function contar(){
  try{
    const api="https://api.github.com/repos/gazzire/Alexandria-Biblioteca/issues";
    const [issues,falas]=await Promise.all([api+"?state=all&per_page=100",api+"/comments?per_page=100&sort=created&direction=desc"].map(u=>fetch(u).then(r=>r.ok?r.json():[])));
    const gente={},codigo={},voto={};
    const somar=(c,tipo,u)=>{if(u&&u.type!="Bot"){const g=gente[c]=gente[c]||[new Set(),new Set(),new Set()];g[tipo].add(u.login)}};
    for(const x of issues){  // da mais nova para a mais antiga: vale o último voto de cada pessoa
      const c=/^\\[([A-Z]{3}-\\d{4})\\]/.exec(x.title);
      if(!c||x.pull_request||x.title.includes("ocultado pela moderação"))continue;
      codigo[x.url]=c[1];
      const tipo=x.title.includes("❤")?0:x.title.includes("❌")?2:1;
      if(tipo!=1){const chave=c[1]+"|"+(x.user&&x.user.login);if(voto[chave])continue;voto[chave]=1}
      somar(c[1],tipo,x.user);
    }
    for(const f of falas)if(codigo[f.issue_url])somar(codigo[f.issue_url],1,f.user);
    for(const c in gente)conta[c]=gente[c].map(g=>g.size);
    mostrar();
  }catch(e){}
}
function cartao(i){
  const d=el("details"),s=el("summary");
  s.append(el("b",i.n),el("small",(i.o?T.oficial+i.o+" · ":"")+(T.tipos[i.t]||i.t)+" · "+(i.v?T.icone[i.v]:T.nao)),el("p",lingua=="en"?i.de:i.d),icones(i));
  d.append(s);
  const corpo=el("div");d.append(corpo);
  let pronto=false;
  d.ontoggle=async()=>{
    if(!d.open||pronto)return;
    pronto=true;
    if(i.m&&!i.p){
      corpo.replaceChildren(el("p",T.carregando,"meta"));
      try{const r=await fetch("detalhes/"+i.c+".json");if(!r.ok)throw 0;Object.assign(i,await r.json())}
      catch(e){pronto=false;corpo.replaceChildren(el("p",T.falhou,"meta"));return}
    }
    corpo.replaceChildren();
    detalhar(i,corpo);
  };
  return d;
}
function detalhar(i,d){
  const p=(i.p||[])[(i.p||[]).length-1];
  if(p){
    d.append(el("p",T.selo[p.veredito]),el("p",T.versao(p.commit.slice(0,7),p.data),"meta"));
    if(p.cobertura){
      const f=el("ul");
      Object.entries(p.fora||{}).sort((a,b)=>b[1][0]-a[1][0]).forEach(([m,[n,ex]])=>{const li=el("li",(T.motivos[m]||m)+": "+n);li.append(el("p",T.ex+ex.join(", "),"meta"));f.append(li)});
      d.append(el("p",T.parcial(p.cobertura[0],p.cobertura[1])),f);
    }
    if(i.p.length>1)d.append(el("p",T.antes(T.veredito[i.p[0].veredito]||i.p[0].veredito,i.p[0].data,T.veredito[p.veredito]||p.veredito),"meta"));
    [["alto",T.alto],["medio",T.medio]].forEach(([nivel,titulo])=>{
      const r=p.riscos.filter(x=>x[0]==nivel);
      if(!r.length)return;
      const u=el("ul");
      r.slice(0,5).forEach(x=>{const en=lingua=="en",li=el("li",x[en?4:1]);li.append(el("p",T.fazer+x[en?5:3],"meta"),el("p",x[2],"meta"));u.append(li)});
      d.append(el("p",titulo+" ("+r.length+")"),u);
      if(r.length>5)d.append(el("p",T.maisN(r.length-5),"meta"));
    });
    if(p.leitura){
      const u=el("ul"),repo=i.l.split("/tree/")[0].replace(/\\/+$/,"");
      Object.entries(p.leitura.achados).forEach(([nome,lista])=>{
        const li=el("li",T.leitor[nome]+(lista.length?"":": "+T.nenhum));
        lista.forEach(([arq,n])=>{
          const linha=el("p",undefined,"meta"),a=el("a",arq+":"+n);
          a.href=repo+"/blob/"+p.commit+"/"+arq.split("/").map(encodeURIComponent).join("/")+"#L"+n;a.target="_blank";a.rel="noopener noreferrer";
          linha.append(a);li.append(linha);
        });
        u.append(li);
      });
      d.append(el("p",T.olhar),u,el("p",T.varridos(p.leitura.lidos,p.leitura.total,p.leitura.sobrou),"meta"));
    }
    if(p.revisao){
      const v=el("ul");
      p.revisao.alertas.forEach(a=>v.append(el("li",a.tipo+": "+CLASSE[a.classe]+". "+a.motivo)));
      d.append(el("p",T.revisao),v);
    }
  }else d.append(el("p",T.semParecer,"meta"));
  if(i.x){
    const x=i.x,u=el("ul");
    d.append(el("p",T.outra(x.por,T.veredito[x.veredito]||x.veredito)),el("p",T.apoio(x.commit.slice(0,7),x.conferencia.confere,x.conferencia.total),"meta"));
    if(p&&p.commit!=x.commit)d.append(el("p",T.outraVersao,"meta"));
    x.riscos.slice(0,5).forEach(r=>{const li=el("li",r[1]);li.append(el("p",r[2],"meta"));u.append(li)});
    d.append(u);
  }
  if(i.l.startsWith("https://github.com/")){const a=el("a",T.abrir);a.href=i.l;a.target="_blank";a.rel="noopener noreferrer";d.append(a)}
  const c=el("p"),link=(texto,url)=>{const a=el("a",texto);a.href=url;a.target="_blank";a.rel="noopener noreferrer";return a};
  c.append(link(T.comentar,REPO+"/issues/new?title="+encodeURIComponent("["+i.c+"] "+i.n)+"&body="+encodeURIComponent(T.modelo)),
    " · ",link(T.ver,REPO+"/issues?q="+encodeURIComponent('is:issue "'+i.c+'"')));
  d.append(c,el("p",i.c,"meta"));
}
function mostrar(){
  const termos=limpa($("q").value).split(/\\s+/).filter(Boolean);
  const r=D.filter(i=>(tipo=="Todos"||(tipo=="★ Oficiais"?i.o:i.t==tipo))&&termos.every(t=>i.b.includes(t)));
  // rank da Alexandria: oficiais primeiro, depois ❤️ menos ❌ (empate segue a ordem alfabética)
  const nota=i=>{const n=conta[i.c];return n?n[0]-n[2]:0};
  r.sort((a,b)=>(!a.o-!b.o)||(nota(b)-nota(a)));
  $("lista").replaceChildren(...r.slice(0,max).map(cartao));
  $("total").textContent=r.length?r.length.toLocaleString(T.loc)+" "+T.itens[r.length==1?0:1]:T.nada;
  $("mais").hidden=r.length<=max;
}
["Todos","★ Oficiais","Plugin","MCP","Skill","Agente","Engenharia Reversa"].forEach(t=>{
  const b=el("button",t);b.setAttribute("aria-pressed",t==tipo);
  b.onclick=()=>{tipo=t;max=40;[...$("tipos").children].forEach(c=>c.setAttribute("aria-pressed",c==b));mostrar()};
  b.dataset.tipo=t;$("tipos").append(b);
});
function traduzir(){
  T=TEXTO[lingua];
  document.documentElement.lang=T.loc;document.title=T.titulo;
  ["titulo","sub","aviso","mais","legenda","nota","regras"].forEach(k=>$(k).textContent=T[k]);
  $("q").placeholder=T.busca;$("q").setAttribute("aria-label",T.busca);
  [...$("tipos").children].forEach(b=>b.textContent=T.tipos[b.dataset.tipo]||b.dataset.tipo);
  [...$("idioma").children].forEach(b=>b.setAttribute("aria-pressed",b.dataset.lingua==lingua));
  mostrar();
}
["pt","en"].forEach(l=>{
  const b=el("button",l.toUpperCase());b.dataset.lingua=l;
  b.onclick=()=>{lingua=l;try{localStorage.setItem("lingua",l)}catch(e){}traduzir()};
  $("idioma").append(b);
});
let espera;
$("q").oninput=()=>{clearTimeout(espera);espera=setTimeout(()=>{max=40;mostrar()},150)};
$("mais").onclick=()=>{max+=40;mostrar()};
traduzir();
contar();
</script></body></html>
"""


def embutir(itens):
    bruto = json.dumps(itens, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    return MODELO.replace("__DADOS__", bruto)


def gerar(pasta, itens):
    (pasta / "detalhes").mkdir(parents=True, exist_ok=True)
    leves = []
    for i in itens:
        leve = {k: v for k, v in i.items() if k not in ("p", "x")}
        if i["p"]:
            leve["v"] = i["p"][-1]["veredito"]
        if i["p"] or i["x"]:
            leve["m"] = 1  # tem detalhes para baixar
            (pasta / "detalhes" / (i["c"] + ".json")).write_text(
                json.dumps({"p": i["p"], "x": i["x"]}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        leves.append(leve)
    (pasta / "index.html").write_text(embutir(leves), encoding="utf-8")
    completos = [dict(i, **({"v": i["p"][-1]["veredito"]} if i["p"] else {})) for i in itens]
    (pasta / "alexandria.html").write_text(embutir(completos), encoding="utf-8")


if __name__ == "__main__":
    itens = dados()
    gerar(Path(sys.argv[1] if len(sys.argv) > 1 else "publico"), itens)
    print("%d itens no site" % len(itens))
