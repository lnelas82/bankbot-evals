"""Integração BankBot Evals -> Qadence.

    python -m integracoes.qadence sincronizar [--simular]  # cria/atualiza projeto, stories, casos e planos
    python -m integracoes.qadence enviar results/agente.json [--simular]

Configuração no .env (nunca versionado):
    QADENCE_URL=http://127.0.0.1:8000
    QADENCE_EMAIL / QADENCE_PASSWORD   só para sincronizar (utilizador QA Lead ou admin)
    QADENCE_TOKEN=qad_...              token de API do projeto, só para enviar resultados

`sincronizar` é idempotente: encontra o que já existe pelo prefixo do título (ex.: "DAD-03 |"), cria o
que falta e atualiza só o que mudou no repositório. Os campos que o repositório não gere (estado, dados de
teste, critérios de aceitação...) são preservados. Com --simular mostra as diferenças sem escrever. Grava os IDs do Qadence em integracoes/qadence/mapeamento.json (não versionado,
porque é específico de cada instalação).
"""

import argparse
import json
import os
import sys
from pathlib import Path

from . import catalogo, junit
from .cliente import ErroQadence, Qadence

RAIZ = catalogo.RAIZ
MAPEAMENTO = Path(__file__).resolve().parent / "mapeamento.json"
PROJETO = "BankBot Evals"


def _env() -> None:
    env = RAIZ / ".env"
    if env.exists():
        for linha in env.read_text(encoding="utf-8").splitlines():
            if "=" in linha and not linha.lstrip().startswith("#"):
                k, v = linha.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


def _obrigatoria(nome: str) -> str:
    valor = os.environ.get(nome, "").strip()
    if not valor:
        sys.exit(f"Falta {nome} no .env (ver integracoes/qadence/__main__.py).")
    return valor


def _prefixo(titulo: str) -> str:
    return titulo.split(" |", 1)[0].strip()


def _diferencas(tipo: str, chave: str, antes: dict, depois: dict, campos: list[str]) -> None:
    print(f"~ {tipo} {chave}: {', '.join(campos)}")
    for c in campos:
        a, b = str(antes[c]), str(depois[c])
        i = next((n for n, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
        for sinal, texto in (("-", a), ("+", b)):
            print(f"    {sinal} {c}: …{texto[max(0, i - 30):i + 130]!r}")


def sincronizar(simular: bool = False) -> None:
    q = Qadence(_obrigatoria("QADENCE_URL"))
    q.login(_obrigatoria("QADENCE_EMAIL"), _obrigatoria("QADENCE_PASSWORD"))

    projeto = next((p for p in q.get("/api/projects") if p["name"] == PROJETO), None)
    if projeto is None:
        if simular:
            sys.exit(f"[simulação] o projeto {PROJETO} não existe: seria criado com todo o catálogo.")
        projeto = q.post("/api/projects", {"name": PROJETO, "project_type": "api", "description":
                         "Avaliação de um assistente bancário com IA (Banco Farol, fictício). Sincronizado a partir do repositório bankbot-evals."})
        print(f"+ projeto {PROJETO} (#{projeto['id']})")
    pid = projeto["id"]

    existentes = {_prefixo(s["title"]): s for s in q.get(f"/api/projects/{pid}/user-stories")}
    ids_story = {}
    for s in catalogo.stories():
        story = existentes.get(s["chave"])
        if story is None and simular:
            print(f"[simulação] + story {s['chave']}")
            story = {"id": 0}
        elif story is None:
            story = q.post("/api/user-stories", {"project_id": pid, "title": s["title"], "description": s["description"],
                                                 "acceptance_criteria": "Coberta pelos casos de teste ligados a esta regra."})
            print(f"+ story {s['chave']}")
        else:
            corpo, mudou = catalogo.atualizacao(story, s, catalogo.GERIDOS_STORY, catalogo.PRESERVADOS_STORY)
            if corpo:
                _diferencas("story", s["chave"], story, corpo, mudou)
                if not simular:
                    q.put(f"/api/user-stories/{story['id']}", corpo)
        ids_story[s["chave"]] = story["id"]

    casos_existentes = {_prefixo(c["title"]): c for c in q.get(f"/api/projects/{pid}/test-cases")}
    mapa = {"url": q.url, "projeto": pid, "planos": {}, "casos": {}}
    por_suite: dict[str, list[int]] = {}
    for c in catalogo.casos():
        tc = casos_existentes.get(c["id"])
        if tc is None and simular:
            print(f"[simulação] + caso {c['id']}")
            continue
        if tc is None:
            corpo = {k: c[k] for k in ("title", "objective", "steps", "expected_result", "priority", "test_type")}
            tc = q.post("/api/test-cases", {**corpo, "user_story_id": ids_story[c["regra"]], "origin": "manual"})
            print(f"+ caso {c['id']} -> TC-{tc['id']}")
        else:
            corpo, mudou = catalogo.atualizacao(tc, {**c, "user_story_id": ids_story[c["regra"]]},
                                                catalogo.GERIDOS_CASO, catalogo.PRESERVADOS_CASO)
            if corpo:
                _diferencas("caso", f"{c['id']} (TC-{tc['id']})", tc, corpo, mudou)
                if not simular:
                    q.put(f"/api/test-cases/{tc['id']}", corpo)
        mapa["casos"][c["id"]] = {"tc": tc["id"], "plano": c["suite"]}
        por_suite.setdefault(c["suite"], []).append(tc["id"])

    if simular:
        print("[simulação] nada foi escrito no Qadence.")
        return

    planos = {p["name"]: p for p in q.get(f"/api/projects/{pid}/test-plans")}
    for suite, cfg in catalogo.SUITES.items():
        corpo = {"project_id": pid, "name": cfg["nome"], "status": "active", "test_case_ids": por_suite.get(suite, []),
                 "description": f"Casos de {', '.join(cfg['ficheiros'])} (BankBot Evals)."}
        plano = planos.get(cfg["nome"])
        plano = q.put(f"/api/test-plans/{plano['id']}", corpo) if plano else q.post("/api/test-plans", corpo)
        mapa["planos"][suite] = plano["id"]
        print(f"= plano {cfg['nome']} (#{plano['id']}): {len(corpo['test_case_ids'])} casos")

    MAPEAMENTO.write_text(json.dumps(mapa, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Mapeamento: {MAPEAMENTO.relative_to(RAIZ)} ({len(mapa['casos'])} casos)")


def enviar(resultado: str, simular: bool) -> None:
    if MAPEAMENTO.exists():
        mapa = json.loads(MAPEAMENTO.read_text(encoding="utf-8"))
    elif simular:  # IDs provisórios, só para ver o JUnit antes da primeira sincronização
        print("! sem mapeamento: a simular com IDs TC provisórios")
        mapa = {"casos": {c["id"]: {"tc": i, "plano": c["suite"]} for i, c in enumerate(catalogo.casos(), 1)}}
    else:
        sys.exit("Sem mapeamento: corra primeiro `python -m integracoes.qadence sincronizar`.")
    dados = json.loads((RAIZ / resultado).read_text(encoding="utf-8"))
    grupos, sem_mapa = junit.agrupar(dados["results"]["results"], mapa)
    if sem_mapa:
        print(f"! casos sem correspondência no Qadence (sincronize primeiro): {', '.join(sem_mapa)}")
    q = None if simular else Qadence(_obrigatoria("QADENCE_URL"), _obrigatoria("QADENCE_TOKEN"))
    for (plano, modelo), itens in sorted(grupos.items()):
        xml = junit.para_junit(itens, modelo)
        build = f"{modelo} · {Path(resultado).name}"
        if simular:
            destino = RAIZ / "results" / f"qadence-{plano}-{modelo}.xml"
            destino.parent.mkdir(exist_ok=True)
            destino.write_bytes(xml)
            print(f"[simulação] plano {plano} · {modelo}: {len(itens)} resultados -> {destino.relative_to(RAIZ)}")
            continue
        r = q.enviar_junit(mapa["planos"][plano], xml, build)
        print(f"-> plano {plano} · {modelo}: execução #{r['execution_id']} · {r['passed']} passaram, {r['failed']} falharam, "
              f"{r['not_run']} sem execução" + (f" · {len(r['unmatched_tests'])} sem correspondência" if r["unmatched_tests"] else ""))


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(prog="python -m integracoes.qadence")
    sub = ap.add_subparsers(dest="comando", required=True)
    s = sub.add_parser("sincronizar")
    s.add_argument("--simular", action="store_true", help="Mostra as diferenças sem escrever no Qadence.")
    e = sub.add_parser("enviar")
    e.add_argument("resultado", help="Ficheiro JSON do promptfoo, ex.: results/agente.json")
    e.add_argument("--simular", action="store_true", help="Gera o JUnit em results/ sem enviar.")
    args = ap.parse_args()
    _env()
    try:
        sincronizar(args.simular) if args.comando == "sincronizar" else enviar(args.resultado, args.simular)
    except ErroQadence as erro:
        sys.exit(f"Erro: {erro}")


if __name__ == "__main__":
    main()
