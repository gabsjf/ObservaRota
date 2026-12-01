"""
Carrega os dados de exemplo (seed/dados-exemplo.json) no DSpace do ObservaRota pela REST API.

Cria uma comunidade, uma colecao por entity type, os itens e as relacoes entre eles
(autoria, localizacao e "relacionado a"). O tipo de relacao e deduzido dos entity types
dos dois itens, ja que no modelo rbo cada par de tipos tem uma unica relacao possivel.

Uso (a partir da raiz do repositorio):
    python seed/carregar.py            # cria; aborta se a comunidade ja existir
    python seed/carregar.py --reset    # apaga a comunidade de exemplo e recria

A senha do admin vem de DSPACE_ADMIN_PASSWORD ou e perguntada no terminal.
So usa a biblioteca padrao do Python (3.8+).
"""

import argparse
import getpass
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

NOTA_PROVENIENCIA = "Registro de exemplo (fictício) criado por seed/carregar.py para testes do ObservaRota."
NOTA_CONTEUDO = "Conteúdo fictício criado como dado de exemplo para testes do ObservaRota."
TIPOS_COM_PERFIL = {"Pessoa", "Local"}  # dc.description desses tipos ja e a descricao do perfil


class DSpace:
    def __init__(self, server_url):
        self.api = server_url.rstrip("/") + "/api"
        self.csrf = None
        self.auth = None

    def request(self, method, path, body=None, content_type="application/json", params=None):
        url = path if path.startswith("http") else self.api + path
        if params:
            url += "?" + urllib.parse.urlencode(params, doseq=True)
        if body is not None and content_type == "application/json":
            body = json.dumps(body, ensure_ascii=False)
        data = body.encode("utf-8") if isinstance(body, str) else body
        req = urllib.request.Request(url, data=data, method=method)
        req.add_header("Accept", "application/json")
        if data is not None:
            req.add_header("Content-Type", content_type + "; charset=utf-8")
        if self.csrf:
            # DSpace confere o header contra o cookie; os dois carregam o mesmo token
            req.add_header("X-XSRF-TOKEN", self.csrf)
            req.add_header("Cookie", "DSPACE-XSRF-COOKIE=" + self.csrf)
        if self.auth:
            req.add_header("Authorization", self.auth)
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                self._track_csrf(resp.headers)
                raw = resp.read()
                return resp.headers, (json.loads(raw) if raw else None)
        except urllib.error.HTTPError as e:
            self._track_csrf(e.headers)
            detail = e.read().decode("utf-8", "replace")[:500]
            raise SystemExit(f"Erro {e.code} em {method} {url}\n{detail}")

    def _track_csrf(self, headers):
        token = headers.get("DSPACE-XSRF-TOKEN")
        if token:
            self.csrf = token

    def login(self, email, password):
        self.request("GET", "/security/csrf")
        form = urllib.parse.urlencode({"user": email, "password": password})
        headers, _ = self.request("POST", "/authn/login", form, "application/x-www-form-urlencoded")
        self.auth = headers.get("Authorization")
        if not self.auth:
            raise SystemExit("Login falhou: resposta sem header Authorization.")

    def get_all(self, path, key):
        out, page = [], 0
        while True:
            _, data = self.request("GET", path, params={"size": 100, "page": page})
            out += data.get("_embedded", {}).get(key, [])
            if page + 1 >= data["page"]["totalPages"]:
                return out
            page += 1


def metadados(campos):
    """{"dc.title": "x", "rbo.tema": ["a", "b"]} -> formato de metadados da REST API."""
    out = {}
    for campo, valores in campos.items():
        if not isinstance(valores, list):
            valores = [valores]
        out[campo] = [{"value": v, "language": None, "authority": None, "confidence": -1} for v in valores]
    return out


def titulo(obj):
    return obj["metadata"]["dc.title"][0]["value"]


def id_do_link(href):
    return int(href.rstrip("/").rsplit("/", 1)[1])


def main():
    raiz = Path(__file__).resolve().parent
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--server", default="http://localhost:8080/server")
    ap.add_argument("--email", default="admin@observarota.local")
    ap.add_argument("--dados", default=str(raiz / "dados-exemplo.json"))
    ap.add_argument("--reset", action="store_true", help="apaga a comunidade de exemplo existente e recria")
    args = ap.parse_args()

    dados = json.loads(Path(args.dados).read_text(encoding="utf-8"))
    password = os.environ.get("DSPACE_ADMIN_PASSWORD") or getpass.getpass(f"Senha de {args.email}: ")

    ds = DSpace(args.server)
    ds.login(args.email, password)
    print(f"Logado como {args.email}")

    # --- comunidade ---------------------------------------------------------------
    nome_com = dados["comunidade"]["nome"]
    existentes = [c for c in ds.get_all("/core/communities/search/top", "communities") if titulo(c) == nome_com]
    if existentes and not args.reset:
        raise SystemExit(f"A comunidade '{nome_com}' ja existe. Use --reset para apagar e recriar.")
    for c in existentes:
        ds.request("DELETE", f"/core/communities/{c['uuid']}")
        print(f"Apagada comunidade existente {c['uuid']} (e tudo dentro dela)")

    _, com = ds.request("POST", "/core/communities", {"metadata": metadados({
        "dc.title": nome_com,
        "dc.description.abstract": dados["comunidade"]["descricao"],
    })})
    print(f"Comunidade criada: {nome_com}")

    # --- colecoes -----------------------------------------------------------------
    colecoes = {}
    for col in dados["colecoes"]:
        _, c = ds.request("POST", "/core/collections", {"metadata": metadados({
            "dc.title": col["nome"],
            "dspace.entity.type": col["entityType"],
        })}, params={"parent": com["uuid"]})
        colecoes[col["chave"]] = {"uuid": c["uuid"], "entityType": col["entityType"]}
    print(f"{len(colecoes)} colecoes criadas")

    # --- itens --------------------------------------------------------------------
    por_chave = {i["chave"]: i for i in dados["itens"]}
    for item in dados["itens"]:
        item["entityType"] = colecoes[item["colecao"]]["entityType"]

    itens = {}
    for item in dados["itens"]:
        campos = dict(item["metadados"])
        campos["dspace.entity.type"] = item["entityType"]
        campos["dc.description.provenance"] = NOTA_PROVENIENCIA
        if item["entityType"] not in TIPOS_COM_PERFIL:
            campos.setdefault("dc.description", NOTA_CONTEUDO)
        # Os tipos rbo nao tem virtual metadata configurada; sem isso o autor nao
        # apareceria na pagina do item nem no indice de autores.
        if item.get("autores"):
            campos["dc.contributor.author"] = [por_chave[a]["metadados"]["dc.title"] for a in item["autores"]]
        _, criado = ds.request("POST", "/core/items", {
            "name": campos["dc.title"],
            "inArchive": True, "discoverable": True, "withdrawn": False,
            "metadata": metadados(campos),
        }, params={"owningCollection": colecoes[item["colecao"]]["uuid"]})
        itens[item["chave"]] = criado["uuid"]
    print(f"{len(itens)} itens criados")

    # --- relacoes -----------------------------------------------------------------
    labels = {e["id"]: e["label"] for e in ds.get_all("/core/entitytypes", "entitytypes")}
    tipos_rel = {}
    for rt in ds.get_all("/core/relationshiptypes", "relationshiptypes"):
        par = (labels[id_do_link(rt["_links"]["leftType"]["href"])],
               labels[id_do_link(rt["_links"]["rightType"]["href"])])
        tipos_rel.setdefault(par, []).append(rt)

    feitas, total = set(), 0
    for item in dados["itens"]:
        for campo in ("autores", "locais", "relacionados"):
            for outra in item.get(campo, []):
                a, b = item, por_chave[outra]
                if (a["entityType"], b["entityType"]) in tipos_rel:
                    esq, dir_ = a, b
                elif (b["entityType"], a["entityType"]) in tipos_rel:
                    esq, dir_ = b, a
                else:
                    raise SystemExit(f"Nenhum relationship type entre {a['entityType']} e {b['entityType']} "
                                     f"({a['chave']} -> {b['chave']})")
                candidatos = tipos_rel[(esq["entityType"], dir_["entityType"])]
                if len(candidatos) > 1:
                    raise SystemExit(f"Mais de um relationship type entre {esq['entityType']} e {dir_['entityType']}")
                rt = candidatos[0]
                chave_rel = (rt["id"], frozenset((esq["chave"], dir_["chave"])))
                if chave_rel in feitas:
                    continue
                feitas.add(chave_rel)
                uris = f"{ds.api}/core/items/{itens[esq['chave']]}\n{ds.api}/core/items/{itens[dir_['chave']]}"
                ds.request("POST", "/core/relationships", uris, "text/uri-list", params={"relationshipType": rt["id"]})
                total += 1
    print(f"{total} relacoes criadas")

    _, root = ds.request("GET", "")
    print(f"\nPronto. Veja em {root['dspaceUI'].rstrip('/')}/communities/{com['uuid']}")


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        if stream.encoding and stream.encoding.lower() != "utf-8":
            stream.reconfigure(encoding="utf-8")
    main()
