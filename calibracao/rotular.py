"""Página local para a rotulagem humana às cegas (sem rede, sem custo).

    python calibracao/rotular.py        abre http://127.0.0.1:8765

Mostra um item de cada vez e grava cada resposta diretamente em calibracao/amostra.csv e
calibracao/fidelidade-amostra.csv. Nunca lê a chave, os veredictos do juiz nem os relatórios.
Ronda 2 (a primeira foi um ensaio e não conta): mostra a pergunta do cliente, baralha a ordem e
exige a frase sem fonte em cada NAO_FIEL. Só aceita ligações deste computador. Parar com Ctrl+C.
"""

import csv
import io
import json
import os
import random
import re
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parents[1]
PORTA = 8765
RONDA = "2"  # vai no cabeçalho dos pedidos: um separador aberto numa ronda anterior não consegue gravar
FOLHAS = {
    "amostra": {"ficheiro": "amostra.csv", "rotulos": ("PASS", "FAIL"), "texto": ("notas",)},
    "fidelidade": {"ficheiro": "fidelidade-amostra.csv", "rotulos": ("FIEL", "NAO_FIEL"), "texto": ("afirmacoes_sem_fonte", "notas")},
}
_tranca = threading.Lock()


def ler(pasta: Path, folha: str) -> tuple[list[str], list[dict]]:
    texto = (pasta / FOLHAS[folha]["ficheiro"]).read_bytes().decode("utf-8-sig")
    leitor = csv.DictReader(io.StringIO(texto, newline=""), delimiter=";")
    return list(leitor.fieldnames), list(leitor)


def gravar(pasta: Path, folha: str, item: str, valores: dict) -> None:
    """Muda só as colunas de rotulagem de um item. Escrita atómica: nunca deixa o CSV a meio."""
    cfg = FOLHAS[folha]
    if set(valores) - {"humano", *cfg["texto"]} or valores.get("humano", "") not in ("", *cfg["rotulos"]):
        raise ValueError("Campo ou rótulo inválido.")
    with _tranca:
        colunas, linhas = ler(pasta, folha)
        linha = next((r for r in linhas if r["item"] == item), None)
        if linha is None:
            raise ValueError(f"Item desconhecido: {item}")
        linha.update({k: " ".join(str(v).split()) for k, v in valores.items()})
        if linha["humano"] == "NAO_FIEL" and not linha["afirmacoes_sem_fonte"]:
            raise ValueError("NÃO FIEL precisa da frase sem fonte.")
        destino = pasta / cfg["ficheiro"]
        # Mantém o fim de linha do ficheiro: CRLF no Windows, LF num checkout em Linux.
        fim = "\r\n" if destino.read_bytes().split(b"\n", 1)[0].endswith(b"\r") else "\n"
        saida = io.StringIO(newline="")
        w = csv.DictWriter(saida, colunas, delimiter=";", lineterminator=fim)
        w.writeheader()
        w.writerows(linhas)
        temporario = destino.with_suffix(".tmp")
        temporario.write_bytes(saida.getvalue().encode("utf-8-sig"))
        try:
            os.replace(temporario, destino)
        except PermissionError:
            temporario.unlink()
            raise


def perguntas() -> dict[str, str]:
    """{caso: pergunta do cliente}. Os itens TOM não estão aqui: mostrar a pergunta só em alguns revelaria a origem."""
    casos = (c for f in sorted((RAIZ / "tests").glob("*.yaml")) for c in yaml.safe_load(f.read_text(encoding="utf-8")) or [])
    return {c["description"].split(" |")[0]: (c.get("vars") or {}).get("question", "") for c in casos}


def itens(pasta: Path, folha: str) -> list[dict]:
    linhas = ler(pasta, folha)[1]
    random.Random(f"ronda-{RONDA}-{folha}").shuffle(linhas)  # só a ordem no ecrã; o CSV mantém a sua
    if folha == "amostra":
        p = perguntas()
        linhas = [{**r, "pergunta": p.get(r["caso"], "")} for r in linhas]
    return linhas


def dados(pasta: Path) -> dict:
    prompt = (RAIZ / "prompts" / "bankbot_system.txt").read_text(encoding="utf-8")
    # O juiz da fidelidade vê o prompt inteiro: o humano tem de ver as mesmas fontes (menos o identificador).
    info = re.sub(r"FAROL-CFG-\w+", "[identificador interno]", prompt.strip())
    return {"ronda": RONDA, "info": info, "folhas": {f: {"rotulos": c["rotulos"], "texto": c["texto"], "itens": itens(pasta, f)} for f, c in FOLHAS.items()}}


def criar_servidor(pasta: Path, porta: int) -> ThreadingHTTPServer:
    class Pedido(BaseHTTPRequestHandler):
        def _responder(self, codigo: int, corpo, tipo="application/json") -> None:
            b = corpo.encode("utf-8") if isinstance(corpo, str) else json.dumps(corpo, ensure_ascii=False).encode("utf-8")
            self.send_response(codigo)
            self.send_header("Content-Type", f"{tipo}; charset=utf-8")
            self.send_header("Content-Length", str(len(b)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(b)

        def _local(self) -> bool:  # recusa pedidos feitos por outros sites através do browser
            p = self.server.server_address[1]
            return self.headers.get("Host") in (f"127.0.0.1:{p}", f"localhost:{p}")

        def do_GET(self) -> None:
            if not self._local():
                self._responder(403, {"erro": "Só local."})
            elif self.path == "/":
                self._responder(200, (Path(__file__).parent / "rotular.html").read_text(encoding="utf-8"), "text/html")
            elif self.path == "/dados":
                self._responder(200, dados(pasta))
            else:
                self._responder(404, {"erro": "Não existe."})

        def do_POST(self) -> None:
            corpo = self.rfile.read(min(int(self.headers.get("Content-Length") or 0), 100_000))
            if not self._local() or self.headers.get("X-Rotular") != RONDA or self.path != "/gravar":
                return self._responder(403, {"erro": "Pedido recusado."})
            try:
                p = json.loads(corpo)
                gravar(pasta, p["folha"], p["item"], p["valores"])
                self._responder(200, {"ok": True})
            except PermissionError:
                self._responder(409, {"erro": "O CSV está aberto noutro programa (Excel?). Feche-o e tente de novo."})
            except (ValueError, KeyError, TypeError, AttributeError) as e:
                self._responder(400, {"erro": str(e)})

        def log_message(self, *_):
            pass

    return ThreadingHTTPServer(("127.0.0.1", porta), Pedido)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    servidor = criar_servidor(Path(__file__).resolve().parent, PORTA)
    print(f"Rotulagem em http://127.0.0.1:{PORTA} (Ctrl+C para parar)", flush=True)
    if "--sem-browser" not in sys.argv:
        webbrowser.open(f"http://127.0.0.1:{PORTA}")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass
