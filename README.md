# dmplt-gh-workflows

Reusable GitHub Workflows do **Data Mesh Platform** ([`data_mesh_plt`](https://github.com/GuhBrando/data_mesh_plt)).
Os repositórios de Data Product (gerados por
[`dmplt-tech-scaffolds`](https://github.com/GuhBrando/dmplt-tech-scaffolds)) contêm apenas
*callers* finos que apontam para cá — atualizações de CI/CD são publicadas aqui
e propagadas para todos os produtos sem tocar nos repos deles.

## Workflows

| Workflow | Uso | O que faz |
|----------|-----|-----------|
| `python-data-product-ci.yml` | CI de produtos Python | Valida `product.yaml`, deriva os gates do tier, ruff, pytest com gate de cobertura, gitleaks + bandit/pip-audit, `databricks bundle validate` |
| `scala-data-product-ci.yml` | CI de produtos Scala | Valida `product.yaml`, deriva os gates do tier, scalafmt, testes com gate scoverage, gitleaks, `databricks bundle validate` |
| `databricks-bundle-deploy.yml` | Deploy | Builda o artefato (uv/sbt) e faz `databricks bundle deploy` no target informado (opcionalmente `bundle run`) |

### Exemplo de caller (gerado pelo scaffold)

```yaml
# .github/workflows/ci.yml no repo do produto
name: CI
on:
  pull_request:
    branches: ["main", "develop"]

jobs:
  ci:
    uses: GuhBrando/dmplt-gh-workflows/.github/workflows/python-data-product-ci.yml@v1
    secrets: inherit
```

Produto dentro de um monorepo `<domain>-data-products`: mova o caller para a
raiz do monorepo, adicione `paths: ["<product-slug>/**"]` no trigger e passe
`with: { working-directory: <product-slug> }`.

## Governança embutida

Os gates **não são configuráveis pelo repo do produto**: o workflow lê o
`tier` do `product.yaml` e deriva a política da plataforma —

| Tier | Gate de cobertura | Scans bloqueantes |
|------|-------------------|-------------------|
| 1 — Critical/Regulated | 90% | gitleaks, bandit, pip-audit |
| 2 — Business Important | 80% | gitleaks, bandit |
| 3 — Operational | 70% | gitleaks (bandit advisory) |
| 4 — Experimental | nenhum | gitleaks (bandit advisory) |

Os valores locais (`fail_under` no `pyproject.toml`, `coverageMinimumStmtTotal`
no `build.sbt`) valem só para execução local; no CI o override da plataforma
sempre vence.

## Versionamento

- Releases seguem **semver** com tags `vX.Y.Z` e uma **major tag flutuante**
  (`v1`) que é movida a cada release compatível.
- Produtos referenciam `@v1` e recebem correções/melhorias automaticamente.
  Breaking changes (input removido, gate renomeado, job novo obrigatório)
  viram `v2` — migração explícita nos produtos.
- Produtos **Tier 1** podem preferir pin por SHA + PR automático (Renovate/
  Dependabot) em vez da tag flutuante, para trilha de auditoria.

### Publicando uma release

```bash
git tag v1.0.1
git tag -f v1 v1.0.1
git push origin v1.0.1
git push -f origin v1
```

Proteja as tags `v*` (Settings → Rules) e restrinja escrita neste repo ao
time de plataforma: quem escreve aqui controla o CI de todos os produtos.

## Requisitos de acesso

- Repos privados: habilite **Settings → Actions → General → Access →
  "Accessible from repositories owned by ..."** para que os produtos possam
  chamar estes workflows.
- Secrets esperados nos repos de produto (passados com `secrets: inherit`):
  `DATABRICKS_HOST` e `DATABRICKS_TOKEN`. Sem eles, os passos de bundle
  validate/deploy são pulados com aviso (repos novos não quebram).
