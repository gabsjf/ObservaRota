# Modelo de conteúdo — Rota Bio Oceânica (rbo)

Este documento descreve o modelo de dados proposto no DSpace para catalogar o
acervo do ObservaRota. É uma proposta inicial (não havia taxonomia prévia) —
ajustar conforme o uso real.

## Entity types

| Entity Type | Descrição |
|---|---|
| `Artigo` | Artigo científico/acadêmico sobre a rota |
| `Video` | Material audiovisual (documentário, entrevista, registro) |
| `Reportagem` | Matéria jornalística |
| `Noticia` | Nota/notícia curta |
| `Documento` | Relatório técnico, legislação, documento oficial |
| `Pessoa` | Autor, pesquisador, entrevistado |
| `Local` | Local geográfico relacionado ao conteúdo (trecho da rota, município, área marinha protegida) |

Declarados em `dspace-config-overlay/entities/relationship-types.xml` (DSpace não
tem um "entity-type.xml" separado — os tipos nascem das referências em
`<leftType>`/`<rightType>` e são gravados no banco ao rodar `initialize-entities`).

## Relationship types

| Relação | Entre | Justificativa |
|---|---|---|
| `isAuthorOf{Tipo}` / `is{Tipo}OfAuthor` | `Pessoa` ↔ cada tipo de conteúdo | autoria, uma entrada por tipo de conteúdo |
| `isLocationOf{Tipo}` / `is{Tipo}OfLocation` | `Local` ↔ cada tipo de conteúdo | eixo geográfico da rota |
| `isRelatedTo` | mesmo tipo ↔ mesmo tipo (simétrica) | liga itens do mesmo tipo entre si |
| `isRelatedToArtigo` / `isRelatedToReportagem` | `Reportagem` ↔ `Artigo` | exemplo de relação cruzada entre tipos (reportagem que cita um artigo) |

## Esquema de metadados customizado (`rbo`)

Registrado em `dspace-config-overlay/registries/rbo-types.xml`.

| Campo | Uso | Por quê (RAG futuro) |
|---|---|---|
| `rbo.tipoConteudo` | vocabulário controlado | facetas de busca |
| `rbo.tema` | repetível | agrupamento temático — chave para retrieval |
| `rbo.palavraChave` | repetível, livre | enriquece busca/embeddings |
| `rbo.regiao` | texto | eixo geográfico |
| `rbo.resumoEstendido` | texto longo | base textual mais densa para embeddings |
| `rbo.formato` | vocabulário controlado | orienta pipeline de ingestão futuro |
| `rbo.fonte` | texto | proveniência |
| `rbo.dataFato` | data | distinta de `dc.date.issued` |

Campos padrão do Dublin Core (`dc.title`, `dc.date.issued`,
`dc.description.abstract`, `dc.contributor.author`, `dc.language.iso`,
`dc.rights`) continuam sendo usados normalmente.

## Formulários de submissão

Já implementados em `dspace-config-overlay/full-files/` (cópias completas de
`submission-forms.xml` e `item-submission.xml`, com os blocos padrão do DSpace +
os acréscimos do ObservaRota):

- Formulário compartilhado `rboContentStep` (reutilizado por `Artigo`, `Video`,
  `Reportagem`, `Noticia`, `Documento`): título, data de publicação/fato, tipo de
  conteúdo, formato, tema, palavra-chave, região, fonte e resumo estendido. A
  segunda página reaproveita o `traditionalpagetwo` padrão (assunto/resumo/descrição).
- Formulários dedicados `rboPessoaStep` (nome + descrição) e `rboLocalStep`
  (nome do local + região + descrição).
- `submission-map` mapeando cada `collection-entity-type` ao `submission-process`
  correspondente.

**Relações (autoria, localização) não são expostas como campo no formulário de
submissão** — foi uma escolha deliberada para não ter que criar escopos de busca
(`discovery.xml`) específicos por entity type nesta fase. Elas são criadas depois,
pela aba **"Relationships"** na página de edição do item (disponível para qualquer
item com `dspace.entity.type` preenchido), ou via API REST.

## Ganchos para a futura fase de RAG

- REST API (`/server/api/core/items`, `/server/api/discover/search`,
  `/server/api/core/bitstreams/{uuid}/content`) e OAI-PMH (`/server/oai/request`)
  já ficam disponíveis por padrão — serão os pontos de integração do pipeline de
  ingestão/RAG.
- `rbo.resumoEstendido`, `rbo.tema` e `rbo.palavraChave` foram pensados como a
  base textual mais rica para embeddings — vale incentivar bom preenchimento
  desde a catalogação.
- Nenhuma implementação de embeddings/vetorização/RAG nesta fase.
