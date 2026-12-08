# Arcadia

Catálogo de jogos com biblioteca pessoal e avaliações, desenvolvido para a disciplina de
**Programação Orientada a Objetos**.

Usuários comuns navegam pelo catálogo, montam a própria biblioteca (status, horas jogadas e
anotações) e avaliam jogos com notas de 1 a 10. Administradores mantêm o catálogo: cadastram, editam
e removem jogos, ou os importam da [API RAWG](https://rawg.io/apidocs).

- **Backend:** Python, Flask, SQLAlchemy, Flask-Migrate (Alembic), Flask-WTF (CSRF)
- **Banco:** PostgreSQL em produção; SQLite para rodar localmente sem instalar nada
- **Frontend:** templates Jinja com JavaScript puro, consumindo a API JSON
- **Testes:** pytest, com 301 testes (unidade, serviços, repositórios e integração)

## Documentação

| Documento | Conteúdo |
|---|---|
| [docs/POO.md](docs/POO.md) | Pilares de POO aplicados, diagrama de classes e decisões de projeto |
| [docs/API.md](docs/API.md) | Todos os endpoints, com exemplos de chamada e respostas |
| [docs/deploy.md](docs/deploy.md) | Publicação no Render |

## Arquitetura

O código separa regras de negócio de detalhes de infraestrutura, em camadas:

```
app/
├── domain/           Regras de negócio puras: entidades, enums e exceções (sem Flask nem banco)
│   ├── entities/     User (abstrata), RegularUser, AdminUser, Game, Library, LibraryItem, Review
│   ├── enums/        Genre, Platform, GameStatus
│   └── exceptions/   Hierarquia de exceções do domínio (ArcadiaError e subclasses)
├── services/         Casos de uso: AuthService, CatalogService, LibraryService, ReviewService
├── repositories/     Persistência: Repository (abstrata) e uma implementação por entidade
├── persistence/      Modelos do SQLAlchemy (tabelas)
├── integrations/     Cliente e mapeador da API RAWG
├── routes/           Blueprints Flask: API JSON (/api/...) e páginas HTML
├── templates/        Páginas (Jinja)
└── static/           CSS, JavaScript e imagens
tests/                unit/, services/, repositories/, integration/
migrations/           Migrations do banco (Alembic)
scripts/              create_admin.py (cria ou promove administradores)
```

Uma requisição percorre: **rota** (HTTP ↔ JSON) → **serviço** (regras e permissões) → **entidades**
(validações) → **repositório** (banco). As rotas traduzem as exceções do domínio em códigos HTTP.

## Como rodar localmente

### Pré-requisitos

- **Python 3.11 ou superior** (o projeto usa `StrEnum`; foi desenvolvido e testado com o 3.15)
- Git
- PostgreSQL é **opcional**: sem ele, o projeto usa SQLite automaticamente

### 1. Clonar e instalar

```bash
git clone https://github.com/gioxavier7/arcade.git
cd arcade
python -m venv .venv
```

Ative o ambiente virtual:

```bash
# Windows (PowerShell)
.venv\Scripts\Activate.ps1

# Linux / macOS
source .venv/bin/activate
```

Instale as dependências:

```bash
pip install -r requirements.txt
```

### 2. Configurar

Copie o arquivo de exemplo e defina ao menos a `SECRET_KEY`:

```bash
# Windows (PowerShell)
Copy-Item .env.example .env

# Linux / macOS
cp .env.example .env
```

Com só a `SECRET_KEY` preenchida, o banco é um arquivo SQLite em `instance/arcadia.db`. Para usar
PostgreSQL, preencha também `DATABASE_URL`. Para importar jogos da RAWG, preencha `RAWG_API_KEY`.

### 3. Criar as tabelas

```bash
flask --app run db upgrade
```

### 4. Criar um administrador (opcional)

O cadastro pelo site sempre cria contas comuns. Administradores são criados pelo terminal:

```bash
python scripts/create_admin.py                     # cria uma conta administradora nova
python scripts/create_admin.py --promote EMAIL     # promove uma conta já cadastrada
```

### 5. Iniciar

```bash
flask --app run run --debug
```

Acesse **http://127.0.0.1:5000**.

> Use `flask --app run run`, e não `python run.py`. O comando `flask` carrega o `.env` antes de criar
> a aplicação.

O catálogo começa vazio. Para popular, entre como administrador em **/admin**: cadastre jogos
manualmente ou importe da RAWG (precisa da `RAWG_API_KEY`).

### Páginas

| Rota | Página | Acesso |
|---|---|---|
| `/` | Início | Público |
| `/catalogo` | Catálogo com busca e filtros | Público |
| `/jogos/<id>` | Detalhes, avaliações e ações do jogo | Público |
| `/cadastro`, `/entrar` | Cadastro e login | Visitantes |
| `/biblioteca` | Biblioteca pessoal | Logado |
| `/perfil` | Perfil e avaliações do usuário | Logado |
| `/admin` | Administração do catálogo e importação RAWG | Administrador |

## Testes

```bash
pytest
```

Não é preciso nenhuma configuração: os testes usam SQLite em memória e uma `SECRET_KEY` própria, e
**nenhum teste chama a API RAWG de verdade** (as respostas são simuladas). Numa máquina sem `.env`, o
resultado esperado é:

```
266 passed, 35 skipped
```

Os 35 testes pulados são os de integração com PostgreSQL (`tests/integration/test_postgres.py`). Para
rodá-los, crie um banco **chamado `arcadia_test_db`** (o nome é conferido, para que os testes nunca
apaguem outro banco) e defina `TEST_DATABASE_URL` no `.env`. Assim, os 301 testes passam.

| Pasta | Testes | O que cobre |
|---|---|---|
| `tests/unit/` | 71 | Entidades, enums, exceções e o mapeador da RAWG, isolados |
| `tests/services/` | 67 | Regras de negócio e permissões, com repositórios simulados (`Mock`) |
| `tests/repositories/` | 14 | Persistência e conversão entre entidade e tabela |
| `tests/integration/` | 149 | Rotas HTTP de ponta a ponta, permissões, páginas e PostgreSQL |

Comandos úteis:

```bash
pytest tests/unit                       # só uma camada
pytest -k library                       # só testes com "library" no nome
pytest --cov=app --cov-report=term      # cobertura de código
```
