# Deploy no Render

O `render.yaml` na raiz descreve tudo: um web service (`arcadia`) e um PostgreSQL (`arcadia-db`),
ambos no plano gratuito, na região Virginia.

## Limites do plano gratuito

- O web service **hiberna após 15 minutos sem acessos**; o primeiro acesso depois disso leva cerca de 1 minuto.
- O PostgreSQL gratuito **expira 30 dias após a criação** e não tem backups. Antes disso, exporte os dados
  (seção "Backup") ou faça upgrade do banco.
- Sem shell nem pre-deploy: as migrations rodam no início do serviço (`startCommand`), e a conta
  administradora é criada a partir do seu computador (seção "Conta administradora").

## 1. Criar os serviços

1. Envie o código para o GitHub (`git push`).
2. No Render: **New → Blueprint**, escolha o repositório `arcade` e confirme.
3. O Render pede o valor de `RAWG_API_KEY`: use a mesma chave do seu `.env`.
   `SECRET_KEY` é gerada pelo Render; `DATABASE_URL` vem do banco automaticamente.
4. Aguarde o build. O log do serviço deve mostrar a migration `create initial tables` e o gunicorn iniciando.

## 2. Conta administradora

O cadastro pelo site sempre cria contas comuns. Para ter um admin no banco do Render, rode o script
localmente apontando para o banco da nuvem. No painel do `arcadia-db`, copie a **External Database URL**
e, no PowerShell, na raiz do projeto:

```powershell
.venv\Scripts\Activate.ps1
$env:DATABASE_URL = "<External Database URL>"
python scripts/create_admin.py                   # ou: --promote email@exemplo.com
Remove-Item Env:DATABASE_URL
```

O script mostra em qual banco está operando antes de pedir os dados: confira se aparece `postgresql (arcadia)`.
A variável vale só para aquele terminal; o `.env` não é alterado.

## 3. Dados

O banco da nuvem começa vazio. Duas opções:

- **Começar do zero (recomendado):** entre como admin e importe os jogos pela aba "Importar da RAWG".
- **Copiar os dados locais** (usuários, jogos, bibliotecas e avaliações), depois do primeiro deploy,
  com as tabelas já criadas:

  ```powershell
  & "C:\Program Files\PostgreSQL\14\bin\pg_dump.exe" -U postgres -d arcadia_db `
      --data-only --no-owner --no-privileges --exclude-table-data=alembic_version -f arcadia-dados.sql
  & "C:\Program Files\PostgreSQL\14\bin\psql.exe" "<External Database URL>" -v ON_ERROR_STOP=1 -f arcadia-dados.sql
  Remove-Item arcadia-dados.sql
  ```

  Só funciona com o banco da nuvem vazio. O arquivo contém os hashes de senha: apague-o depois.

## Backup

```powershell
& "C:\Program Files\PostgreSQL\14\bin\pg_dump.exe" "<External Database URL>" --no-owner --no-privileges -f arcadia-backup.sql
```

Se o `pg_dump` 14 recusar o servidor por diferença de versão, use a ferramenta de exportação do painel
do Render ou instale o client do PostgreSQL na mesma versão do banco.

## Variáveis de ambiente

| Variável | Origem | Função |
|---|---|---|
| `DATABASE_URL` | banco do Render | Conexão; `postgres://` é convertido para o driver `psycopg` |
| `SECRET_KEY` | gerada pelo Render | Assina a sessão e o token CSRF |
| `RAWG_API_KEY` | informada no painel | Busca e importação de jogos |
| `SESSION_COOKIE_SECURE` | `true` | Cookie de sessão só via HTTPS |
| `TRUST_PROXY` | `true` | Confia no proxy HTTPS do Render (`X-Forwarded-Proto`) |
| `PYTHON_VERSION` | `3.15` | Mesma versão usada nos testes locais |
