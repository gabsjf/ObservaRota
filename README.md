# ObservaRota — Backend DSpace (Rota Bio Oceânica)

Backend de repositório digital para o observatório ObservaRota, baseado no
[DSpace](https://github.com/DSpace/DSpace) (branch `dspace-8_x`, DSpace 8.6-SNAPSHOT), adaptado para
categorizar conteúdo sobre a Rota Bio Oceânica (artigos, vídeos, reportagens,
notícias, documentos). O front-end deste repositório é apenas uma UI de teste
temporária (dspace-angular); o front-end definitivo será o do ObservaRota.

Veja o modelo de conteúdo (entity types, relações, metadados) em
[`docs/modelo-conteudo-rbo.md`](docs/modelo-conteudo-rbo.md).

## Pré-requisitos

- Docker Desktop (com Docker Compose v2+) funcionando.
- Git.
- PowerShell (os scripts em `scripts/` são `.ps1`).
- Python 3.8+ (só para carregar os dados de exemplo; usa apenas a biblioteca padrão).

## Subindo o ambiente do zero

```powershell
# 1. Clona o DSpace (branch dspace-8_x) e builda as imagens
.\scripts\setup.ps1

# 2. Sobe o backend (Tomcat + Postgres + Solr)
cd dspace-backend
docker compose -p observarota up -d

# 3. Carrega o esquema de metadados customizado "rbo"
docker compose -p observarota -f docker-compose.yml -f docker-compose-cli.yml run --rm dspace-cli registry-loader -metadata /dspace/config/registries/rbo-types.xml

# 4. Carrega os entity types e relationship types customizados
docker compose -p observarota -f docker-compose.yml -f docker-compose-cli.yml run --rm dspace-cli initialize-entities -f /dspace/config/entities/relationship-types.xml

# 5. Cria o usuário administrador
docker compose -p observarota -f docker-compose.yml -f docker-compose-cli.yml run --rm dspace-cli create-administrator -e admin@observarota.local -f Admin -l ObservaRota -p "TROQUE_ESTA_SENHA" -c pt

# 6. Valida a REST API
curl http://localhost:8080/server/api
curl http://localhost:8080/server/api/authn/status
```

### UI de teste (dspace-angular) — opcional e temporária

Só subir depois da REST API validada:

```powershell
docker compose -p observarota -f docker-compose.yml -f docker-compose-angular.yml up -d
```

Acesse `http://localhost:4001` e faça login com o admin criado no passo 5.
O `docker-compose-angular.yml` vem de `deploy/` (copiado pelo `apply-overlay.ps1`) e
substitui o do DSpace: publica a UI na porta 4001 e usa a imagem de produção (`-dist`).
Para mudar a porta, altere esse arquivo e também `dspace.ui.url` /
`rest.cors.allowed-origins` em `deploy/local.cfg`.
Quando o front-end real do ObservaRota existir, basta não incluir esse `-f`
no `up` para não subir essa UI.

### Dados de exemplo — opcional

Para não começar com o repositório vazio, `seed/carregar.py` cria pela REST API a
comunidade **"ObservaRota — dados de exemplo"**, com uma coleção por entity type, 35 itens
(8 pessoas, 8 locais, 4 artigos, 3 vídeos, 4 reportagens, 5 notícias, 3 documentos) e as
relações de autoria, localização e "relacionado a" entre eles. Rode a partir da raiz do
repositório, com o backend no ar:

```powershell
$env:DSPACE_ADMIN_PASSWORD = "<senha do admin>"   # ou omita e o script pergunta
python seed/carregar.py            # recusa se a comunidade já existir
python seed/carregar.py --reset    # apaga a comunidade de exemplo (e tudo dentro) e recria
```

Pessoas, veículos e conteúdos são **fictícios**; os locais são reais. Para deixá-los de
fora de algo (por exemplo, da futura ingestão do RAG), filtre pela comunidade. Cada item
também leva `dc.description.provenance` marcando-o como exemplo, mas esse campo só é
visível para administradores. Os dados ficam em
`seed/dados-exemplo.json`: para adicionar itens, basta editar o JSON e rodar com `--reset`.

## Recriando o ambiente (dspace-backend/ é efêmero)

`dspace-backend/` não é versionado neste repositório (está no `.gitignore`) —
só o que o próprio ObservaRota escreveu fica no git:

```
docs/                     documentação do modelo de conteúdo
dspace-config-overlay/    metadados "rbo" e entity/relationship types customizados
deploy/local.cfg          configuração do DSpace (fonte da verdade)
deploy/docker-compose-angular.yml  UI de teste (porta 4001)
scripts/                  automação de clone + aplicação do overlay
seed/                     dados de exemplo (fictícios) + script de carga
```

Para recriar `dspace-backend/` do zero em qualquer máquina: `./scripts/setup.ps1`.

## Próximos passos (fora de escopo desta fase)

- Integração com o front-end real do ObservaRota (atualizar `rest.cors.allowed-origins`
  em `deploy/local.cfg`).
- Pipeline de ingestão + RAG sobre o conteúdo catalogado (consumindo a REST API /
  OAI-PMH do DSpace) — fase futura, não implementada aqui.
