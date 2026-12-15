"""Cliente HTTP mínimo para a API do Qadence (só biblioteca padrão)."""

import json
import urllib.error
import urllib.request


class ErroQadence(RuntimeError):
    pass


class Qadence:
    def __init__(self, url: str, token: str | None = None):
        self.url = url.rstrip("/")
        self.token = token

    def _pedido(self, metodo: str, caminho: str, corpo=None, tipo="application/json"):
        dados = None
        if corpo is not None:
            dados = corpo if isinstance(corpo, bytes) else json.dumps(corpo).encode("utf-8")
        pedido = urllib.request.Request(f"{self.url}{caminho}", data=dados, method=metodo)
        if dados is not None:
            pedido.add_header("Content-Type", tipo)
        if self.token:
            pedido.add_header("Authorization", f"Bearer {self.token}")
        try:
            with urllib.request.urlopen(pedido, timeout=60) as resposta:
                texto = resposta.read().decode("utf-8")
                return json.loads(texto) if texto else None
        except urllib.error.HTTPError as e:
            detalhe = e.read().decode("utf-8", errors="replace")[:500]
            raise ErroQadence(f"{metodo} {caminho} -> HTTP {e.code}: {detalhe}") from None
        except urllib.error.URLError as e:
            raise ErroQadence(f"Sem ligação ao Qadence em {self.url}: {e.reason}") from None

    def get(self, caminho):
        return self._pedido("GET", caminho)

    def post(self, caminho, corpo):
        return self._pedido("POST", caminho, corpo)

    def put(self, caminho, corpo):
        return self._pedido("PUT", caminho, corpo)

    def login(self, email: str, password: str) -> None:
        self.token = self.post("/api/auth/login", {"email": email, "password": password})["access_token"]

    def enviar_junit(self, plano_id: int, xml: bytes, build: str) -> dict:
        from urllib.parse import urlencode
        return self._pedido("POST", f"/api/ci/results?{urlencode({'plan_id': plano_id, 'build': build})}", xml, "application/xml")
