"""Gera UMA página HTML local de rotulagem com as três tarefas pendentes.

Tarefas (as amostras estão em rotulos/<tarefa>/amostra.csv):
  dupla_v2      60 fotos novas, rotuladas por DUAS pessoas, separadas e sem conversar (kappa sob a v2)
  zeros         227 fotos cuja leitura foi registrada como 0: o que o display mostra de verdade?
  reconferencia 3 fotos do teste em que a conferência antiga parece ter errado a digitação

A página mostra só a foto: nenhum valor do CSV, nenhuma sugestão do modelo, nenhum rótulo
de outra pessoa (esquema, regra 6). Quem abre digita o próprio nome e escolhe a tarefa.
O progresso fica salvo no navegador (por pessoa e por tarefa); "Exportar CSV" baixa o resultado,
que deve ser salvo em rotulos/<tarefa>/rotulos_<nome>.csv.

Por padrão a página aponta para o caminho local das fotos em DADOS (só funciona neste computador).
Com --embutir, as fotos vão DENTRO do HTML (base64) e o arquivo funciona em qualquer computador:
é o arquivo para enviar aos rotuladores. ATENÇÃO: esse arquivo CONTÉM fotos do cliente. Ele fica em
saidas/ (ignorada pelo git) e só pode ir para quem rotula, por canal privado; nunca para o repositório,
para um link público ou para fora do grupo. Apague as cópias quando a rotulagem terminar.

Uso (na raiz do repositório):
    python ferramentas/pagina_rotulagem.py --dados D:/programing/cesar/VC/braintech/data
    python ferramentas/pagina_rotulagem.py --dados D:/programing/cesar/VC/braintech/data --embutir
"""

import argparse
import base64
import csv
import json
from pathlib import Path

TAREFAS = {
    "dupla_v2": "Dupla às cegas (60 fotos novas) — duas pessoas, cada uma sozinha",
    "zeros": "Zeros (227 fotos registradas como 0) — transcrever o que o display mostra",
    "reconferencia": "Reconferência (3 fotos) — transcrever de novo, com atenção a cada dígito",
}

PAGINA = r"""<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8"><title>VoltLens — rotulagem</title>
<style>
 :root{--azul:#1f6feb;--borda:#d0d0cc;--suave:#6b6b66}
 body{margin:0;font:15px/1.45 system-ui,sans-serif;background:#f6f6f4;color:#1d1d1b}
 header{position:sticky;top:0;z-index:2;background:#fff;border-bottom:1px solid var(--borda);padding:10px 16px;display:flex;gap:14px;align-items:center;flex-wrap:wrap}
 main{display:flex;gap:22px;padding:16px;align-items:flex-start}
 #foto{max-width:64vw;max-height:84vh;border:1px solid var(--borda);background:#000;cursor:zoom-in}
 #foto.zoom{max-width:none;max-height:none;cursor:zoom-out}
 .painel{min-width:320px;max-width:380px}
 button{font:inherit;padding:8px 12px;margin:3px 4px 3px 0;border:1px solid #bbb;border-radius:6px;background:#fff;cursor:pointer}
 button.on{background:var(--azul);color:#fff;border-color:var(--azul)}
 input,select{font:inherit;padding:7px;border:1px solid #bbb;border-radius:6px}
 #leitura{width:170px;font-size:20px;letter-spacing:2px}
 .suave{color:var(--suave);font-size:13px}
 .inicio{max-width:640px;margin:40px auto;background:#fff;border:1px solid var(--borda);border-radius:10px;padding:24px}
 .inicio label{display:block;margin:14px 0 4px;font-weight:600}
 .regra{background:#f1f4fa;border-radius:8px;padding:10px 12px;font-size:14px}
 .feito{color:#1a7f37}
</style></head><body>

<div id="tela_inicio" class="inicio">
 <h2>VoltLens — rotulagem às cegas</h2>
 <p class="suave" style="color:#9a6700"><b>Fotos do cliente (Neoenergia):</b> não repasse este arquivo e apague-o quando terminar.</p>
 <p>Rotule <b>só pelo que vê na foto</b>. Não consulte o CSV, o painel, outra pessoa nem esta conversa com ninguém até terminar.</p>
 <label>Seu nome</label><input id="nome" placeholder="ex.: Lucas Rafael" style="width:100%">
 <label>Tarefa</label><select id="tarefa" style="width:100%"></select>
 <p class="suave" id="aviso_dupla">Na dupla às cegas, cada pessoa abre esta página no próprio computador (ou com o próprio nome) e rotula as 60 fotos sozinha.</p>
 <p><button class="on" onclick="comecar()">Começar</button></p>
 <div class="regra"><b>Como decidir (esquema v2, resumo)</b><br>
  1. Dá para ver que é um medidor de energia? Não → <b>não é medidor</b>.<br>
  2. Percorra o display da esquerda para a direita. Algum dígito exige chute ou só se resolve pelo contexto → <b>ilegível</b>. Todos distinguíveis → <b>legível</b>.<br>
  3. A dúvida só conta se você consegue apontar <i>qual</i> dígito e por quê. Se não consegue, é legível.<br>
  4. Se legível, digite a leitura <b>exatamente como aparece</b>, dígito por dígito (os zeros à esquerda podem ficar de fora).<br>
  Esquema completo: <code>rotulos/esquema.md</code>.</div>
</div>

<div id="tela_rotulo" style="display:none">
<header><b id="titulo"></b><span id="quem"></span><span id="prog"></span>
 <button onclick="exportar()">Exportar CSV</button><button onclick="trocar()">Trocar tarefa/pessoa</button>
 <span class="suave">1 legível · 2 ilegível · 3 não é medidor · Enter/→ próxima · ← anterior · clique na foto = zoom</span></header>
<main><img id="foto" onclick="this.classList.toggle('zoom')" alt="foto">
<div class="painel">
 <div class="suave" id="nome_foto"></div>
 <p><button id="b_legivel" onclick="classe('legivel')">1 · legível</button>
    <button id="b_ilegivel" onclick="classe('ilegivel')">2 · ilegível</button>
    <button id="b_nao_medidor" onclick="classe('nao_medidor')">3 · não é medidor</button></p>
 <p>Leitura vista no display (só se legível):<br><input id="leitura" inputmode="numeric" autocomplete="off" oninput="salvaLeitura()"></p>
 <p id="falta" class="suave"></p>
 <p><button onclick="ir(-1)">← anterior</button><button onclick="ir(1)">próxima →</button><button onclick="proximaPendente()">próxima pendente</button></p>
</div></main>
</div>

<script>
const AMOSTRAS = __AMOSTRAS__, TITULOS = __TITULOS__;
let tarefa, nome, fotos, st, i;
const sel = document.getElementById("tarefa");
for (const t in AMOSTRAS) { const o = document.createElement("option"); o.value = t; o.textContent = TITULOS[t]; sel.appendChild(o); }
document.getElementById("nome").value = localStorage.getItem("voltlens_nome") || "";
function slug(s){ return s.normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase().trim().replace(/\s+/g,"_").replace(/[^a-z0-9_]/g,""); }
function chave(){ return "voltlens_" + tarefa + "_" + slug(nome); }
function comecar(){
  nome = document.getElementById("nome").value.trim(); tarefa = sel.value;
  if (!nome) { alert("Digite seu nome."); return; }
  localStorage.setItem("voltlens_nome", nome);
  fotos = AMOSTRAS[tarefa]; st = JSON.parse(localStorage.getItem(chave()) || "{}"); i = st._i || 0;
  document.getElementById("tela_inicio").style.display = "none";
  document.getElementById("tela_rotulo").style.display = "";
  document.getElementById("titulo").textContent = TITULOS[tarefa];
  document.getElementById("quem").textContent = "· " + nome;
  mostra();
}
function trocar(){ document.getElementById("tela_rotulo").style.display = "none"; document.getElementById("tela_inicio").style.display = ""; }
function grava(){ st._i = i; localStorage.setItem(chave(), JSON.stringify(st)); }
function completo(r){ return r && r.rotulo && (r.rotulo !== "legivel" || (r.leitura || "").length > 0); }
function mostra(){
  const f = fotos[i], r = st[f.nome] || {};
  const img = document.getElementById("foto"); img.classList.remove("zoom"); img.src = f.caminho;
  img.onerror = () => { document.getElementById("nome_foto").innerHTML = "<b style='color:#cf222e'>foto não encontrada:</b> " + f.caminho; };
  document.getElementById("nome_foto").textContent = (i + 1) + " / " + fotos.length + " · " + f.nome;
  for (const c of ["legivel","ilegivel","nao_medidor"]) document.getElementById("b_" + c).className = r.rotulo === c ? "on" : "";
  const inp = document.getElementById("leitura"); inp.value = r.leitura || ""; inp.disabled = r.rotulo !== "legivel";
  const feitas = fotos.filter(x => completo(st[x.nome])).length;
  document.getElementById("prog").innerHTML = feitas === fotos.length ? "<b class='feito'>todas as " + feitas + " rotuladas — exporte o CSV</b>" : feitas + " de " + fotos.length + " rotuladas";
  document.getElementById("falta").textContent = r.rotulo === "legivel" && !r.leitura ? "Falta digitar a leitura." : "";
}
function classe(c){ const f = fotos[i].nome; st[f] = Object.assign(st[f] || {}, {rotulo: c}); if (c !== "legivel") st[f].leitura = ""; grava(); mostra();
  if (c === "legivel") document.getElementById("leitura").focus(); }
function salvaLeitura(){ const inp = document.getElementById("leitura"); inp.value = inp.value.replace(/\D/g, "");
  const f = fotos[i].nome; st[f] = Object.assign(st[f] || {}, {leitura: inp.value}); grava();
  document.getElementById("falta").textContent = ""; }
function ir(d){ i = Math.max(0, Math.min(fotos.length - 1, i + d)); grava(); mostra(); }
function proximaPendente(){ for (let k = 1; k <= fotos.length; k++) { const j = (i + k) % fotos.length; if (!completo(st[fotos[j].nome])) { i = j; grava(); mostra(); return; } } alert("Todas rotuladas."); }
document.addEventListener("keydown", e => {
  if (document.getElementById("tela_rotulo").style.display === "none") return;
  if (e.target.tagName === "INPUT") { if (e.key === "Enter") ir(1); return; }
  if (e.key === "1") classe("legivel"); if (e.key === "2") classe("ilegivel"); if (e.key === "3") classe("nao_medidor");
  if (e.key === "ArrowRight" || e.key === "Enter") ir(1); if (e.key === "ArrowLeft") ir(-1);
});
function exportar(){
  const pend = fotos.filter(x => !completo(st[x.nome])).length;
  if (pend && !confirm(pend + " foto(s) ainda sem rótulo completo. Exportar mesmo assim?")) return;
  const linhas = [["nome_arquivo","lote","rotulador","rotulo","leitura"]];
  for (const f of fotos) { const r = st[f.nome] || {}; linhas.push([f.nome, f.lote, nome, r.rotulo || "", r.leitura || ""]); }
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([linhas.map(l => l.join(",")).join("\n") + "\n"], {type: "text/csv"}));
  a.download = "rotulos_" + slug(nome) + ".csv"; a.click();
  alert("Envie o arquivo rotulos_" + slug(nome) + ".csv de volta para quem organizou a rotulagem (tarefa: " + tarefa + ").");
}
</script></body></html>
"""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dados", type=Path, required=True, help="pasta com raw_images/<lote>/")
    ap.add_argument("--embutir", action="store_true", help="coloca as fotos dentro do HTML (para enviar)")
    a = ap.parse_args()
    raiz = Path(__file__).resolve().parents[1]

    amostras, faltando = {}, []
    for tarefa in TAREFAS:
        fotos = []
        for r in csv.DictReader((raiz / "rotulos" / tarefa / "amostra.csv").open(encoding="utf-8")):
            caminho = (a.dados / "raw_images" / r["lote"] / r["nome_arquivo"]).resolve()
            if not caminho.exists():
                faltando.append(str(caminho))
                continue
            src = ("data:image/jpeg;base64," + base64.b64encode(caminho.read_bytes()).decode()) if a.embutir else caminho.as_uri()
            fotos.append({"nome": r["nome_arquivo"], "lote": r["lote"], "caminho": src})
        amostras[tarefa] = fotos
    if faltando:
        raise SystemExit(f"{len(faltando)} fotos não encontradas, por exemplo {faltando[0]}")

    html = PAGINA.replace("__AMOSTRAS__", json.dumps(amostras)).replace("__TITULOS__", json.dumps(TAREFAS, ensure_ascii=False))
    saida = raiz / "saidas" / ("rotulagem_com_fotos.html" if a.embutir else "rotulagem.html")
    saida.parent.mkdir(exist_ok=True)
    saida.write_text(html, encoding="utf-8")
    print(f"página: {saida} ({saida.stat().st_size / 1e6:.1f} MB)")
    if a.embutir:
        print("ATENÇÃO: o arquivo contém fotos do cliente. Envie só para quem rotula, por canal privado.")
    print({t: len(f) for t, f in amostras.items()})


if __name__ == "__main__":
    main()
