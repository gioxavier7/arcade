# API do Arcadia

API JSON sob o prefixo `/api`. Localmente, a base é `http://127.0.0.1:5000`.

Os exemplos de resposta foram gerados chamando a própria API, exceto o da busca na RAWG, que é
ilustrativo (o conteúdo vem da RAWG).

## Como funciona a autenticação

A API usa **sessão por cookie** (não usa token Bearer) e **proteção CSRF**.

1. **Toda requisição que altera dados** (`POST`, `PUT`, `PATCH`, `DELETE`) precisa do cabeçalho
   `X-CSRFToken`. Isso inclui o cadastro e o login.
2. O token vem de `GET /api/auth/csrf-token`. O login e o logout devolvem um token novo no campo
   `csrf_token`; use sempre o mais recente.
3. O login cria o cookie de sessão `session`. O cliente precisa reenviar esse cookie nas próximas
   chamadas. O navegador faz isso sozinho; no curl, use `-c`/`-b`; no Postman, o cookie é guardado
   automaticamente.
4. A sessão expira após **1 hora**.

Sem o token CSRF, a resposta é:

```json
// 400
{ "error": "Token CSRF inválido ou ausente." }
```

### Exemplo completo com curl

Funciona no Linux, no macOS e no Git Bash. No PowerShell, use `curl.exe` no lugar de `curl`.

```bash
# 1. Obter o token CSRF (o cookie fica salvo em cookies.txt)
curl -c cookies.txt http://127.0.0.1:5000/api/auth/csrf-token
# copie o valor de "csrf_token" para a variável:
TOKEN="cole-o-token-aqui"

# 2. Cadastrar
curl -b cookies.txt -c cookies.txt -X POST http://127.0.0.1:5000/api/auth/register \
  -H "Content-Type: application/json" -H "X-CSRFToken: $TOKEN" \
  -d '{"name": "Ana", "email": "ana@email.com", "password": "senha12345"}'

# 3. Entrar (a resposta traz um csrf_token novo: atualize a variável)
curl -b cookies.txt -c cookies.txt -X POST http://127.0.0.1:5000/api/auth/login \
  -H "Content-Type: application/json" -H "X-CSRFToken: $TOKEN" \
  -d '{"email": "ana@email.com", "password": "senha12345"}'
TOKEN="token-devolvido-pelo-login"

# 4. Usar rotas autenticadas
curl -b cookies.txt http://127.0.0.1:5000/api/library
curl -b cookies.txt -X POST http://127.0.0.1:5000/api/library \
  -H "Content-Type: application/json" -H "X-CSRFToken: $TOKEN" \
  -d '{"game_id": 1}'
```

## Permissões

| Nível | Quem | Pode |
|---|---|---|
| Público | Qualquer pessoa | Ver catálogo, jogos e avaliações |
| Usuário | Conta logada (`RegularUser` ou `AdminUser`) | Biblioteca e avaliações próprias |
| Admin | Somente `AdminUser` | Cadastrar, editar e remover jogos; buscar e importar da RAWG |

Contas desativadas são tratadas como não logadas: recebem 401 e têm a sessão encerrada.

## Erros

Todo erro devolve um JSON no formato `{"error": "mensagem"}`.

| Código | Significado | Exceção do domínio |
|---|---|---|
| 400 | Dados inválidos, JSON malformado ou CSRF ausente | `ValidationError` |
| 401 | Não logado, sessão expirada ou conta desativada | `AuthenticationError` |
| 403 | Logado, mas sem permissão | `PermissionError` |
| 404 | Recurso não encontrado | `NotFoundError` |
| 409 | Duplicidade (e-mail, jogo ou avaliação já existente) | `DuplicateError` |
| 502 | A API RAWG não respondeu | erro de comunicação |
| 503 | Integração com a RAWG não configurada | `ServiceUnavailableError` |

## Valores aceitos (enums)

| Campo | Valores |
|---|---|
| Gêneros (`genres`) | `action`, `adventure`, `rpg`, `fps`, `strategy`, `simulation`, `racing`, `horror`, `indie` |
| Plataformas (`platforms`) | `pc`, `playstation_4`, `playstation_5`, `xbox_one`, `xbox_series`, `nintendo_switch` |
| Status na biblioteca (`status`) | `backlog`, `playing`, `completed`, `abandoned` |

Os valores não diferenciam maiúsculas de minúsculas (`RPG` e `rpg` são aceitos).

---

## Resumo dos endpoints

| Método | Rota | Acesso | Descrição |
|---|---|---|---|
| GET | `/api/auth/csrf-token` | Público | Obtém o token CSRF |
| POST | `/api/auth/register` | Público | Cria uma conta comum |
| POST | `/api/auth/login` | Público | Entra e cria a sessão |
| GET | `/api/auth/me` | Usuário | Dados da conta logada |
| POST | `/api/auth/logout` | Público | Encerra a sessão |
| GET | `/api/games` | Público | Lista o catálogo |
| GET | `/api/games/<id>` | Público | Detalhes de um jogo |
| GET | `/api/games/search?q=` | Público | Busca por nome |
| GET | `/api/games/genre/<genero>` | Público | Filtra por gênero |
| GET | `/api/games/platform/<plataforma>` | Público | Filtra por plataforma |
| POST | `/api/games` | Admin | Cadastra um jogo |
| PUT | `/api/games/<id>` | Admin | Edita um jogo |
| DELETE | `/api/games/<id>` | Admin | Remove um jogo |
| GET | `/api/games/external/search?q=` | Admin | Busca jogos na RAWG |
| POST | `/api/games/external/import/<rawg_id>` | Admin | Importa um jogo da RAWG |
| GET | `/api/library` | Usuário | Lista a biblioteca |
| POST | `/api/library` | Usuário | Adiciona um jogo |
| DELETE | `/api/library/<game_id>` | Usuário | Remove um jogo |
| PATCH | `/api/library/<game_id>/status` | Usuário | Altera o status |
| PATCH | `/api/library/<game_id>/hours` | Usuário | Soma horas jogadas |
| PATCH | `/api/library/<game_id>/note` | Usuário | Altera a anotação |
| GET | `/api/library/status/<status>` | Usuário | Filtra a biblioteca por status |
| GET | `/api/library/stats` | Usuário | Estatísticas da biblioteca |
| GET | `/api/reviews/game/<game_id>` | Público | Avaliações de um jogo |
| GET | `/api/reviews/game/<game_id>/average` | Público | Nota média de um jogo |
| POST | `/api/reviews/game/<game_id>` | Usuário | Avalia um jogo |
| GET | `/api/reviews/<id>` | Público | Uma avaliação |
| PUT | `/api/reviews/<id>` | Autor | Edita a própria avaliação |
| DELETE | `/api/reviews/<id>` | Autor | Remove a própria avaliação |
| GET | `/api/reviews/my` | Usuário | Avaliações da conta logada |

---

## Autenticação (`/api/auth`)

### `GET /api/auth/csrf-token`

```json
// 200
{ "csrf_token": "IjU2OTU2YTA0YzFh..." }
```

### `POST /api/auth/register`

Cria uma conta **comum**. Não existe rota para criar administradores (veja `scripts/create_admin.py`).

```json
{ "name": "Ana", "email": "ana@email.com", "password": "senha12345" }
```

A senha precisa ter pelo menos 8 caracteres. O e-mail é guardado em minúsculas.

```json
// 201
{
  "id": 2,
  "name": "Ana",
  "email": "ana@email.com",
  "is_active": true,
  "user_type": "RegularUser"
}
```

Erros: `400` (dados inválidos, ex.: `"A senha deve possuir pelo menos 8 caracteres."`) e `409`
(`"Esse e-mail já está cadastrado."`).

### `POST /api/auth/login`

```json
{ "email": "ana@email.com", "password": "senha12345" }
```

```json
// 200
{
  "message": "Login realizado com sucesso.",
  "csrf_token": "IjU2OTU2YTA0YzFh...",
  "user": {
    "id": 2,
    "name": "Ana",
    "email": "ana@email.com",
    "is_active": true,
    "user_type": "RegularUser"
  }
}
```

Erros: `401` (`"E-mail ou senha incorretos."` ou `"Esta conta está desativada."`).

### `GET /api/auth/me`

Devolve o mesmo objeto `user` do login. Erro: `401` se não houver sessão. O campo `user_type`
(`RegularUser` ou `AdminUser`) é o nome da classe do domínio.

### `POST /api/auth/logout`

```json
// 200
{ "message": "Logout realizado com sucesso.", "csrf_token": "IjU2OTU2YTA0YzFh..." }
```

---

## Catálogo (`/api/games`)

### Objeto `Game`

```json
{
  "id": 1,
  "name": "Hollow Knight",
  "description": "Metroidvania em um reino subterrâneo.",
  "developer": "Team Cherry",
  "release_date": "2017-02-24",
  "cover_url": "https://exemplo.com/hk.jpg",
  "genres": ["action", "indie"],
  "platforms": ["pc", "nintendo_switch"]
}
```

### `GET /api/games`

Lista todos os jogos: `200` com uma lista de `Game`.

### `GET /api/games/<id>`

`200` com um `Game`, ou `404` com `{"error": "Jogo não encontrado."}`.

### `GET /api/games/search?q=hollow`

Busca por parte do nome, sem diferenciar maiúsculas. Com `q` vazio, devolve o catálogo inteiro. `200` com uma lista de `Game`.

### `GET /api/games/genre/<genero>` e `GET /api/games/platform/<plataforma>`

Exemplos: `/api/games/genre/rpg` e `/api/games/platform/nintendo_switch`. `200` com uma lista de
`Game`, ou `400` (`"Gênero inválido."` / `"Plataforma inválida."`).

### `POST /api/games` (admin)

```json
{
  "name": "Hollow Knight",
  "description": "Metroidvania em um reino subterrâneo.",
  "developer": "Team Cherry",
  "release_date": "2017-02-24",
  "cover_url": "https://exemplo.com/hk.jpg",
  "genres": ["action", "indie"],
  "platforms": ["pc", "nintendo_switch"]
}
```

| Campo | Obrigatório | Regra |
|---|---|---|
| `name` | sim | texto não vazio; não pode repetir o nome de outro jogo |
| `developer` | sim | texto não vazio |
| `release_date` | sim | data no formato `AAAA-MM-DD` |
| `description` | não | texto; ausente vira `""` |
| `cover_url` | não | texto (URL da capa) |
| `genres`, `platforms` | não | listas de valores dos enums, sem repetição |

Respostas: `201` com o `Game` criado; `400` (dados inválidos); `401`; `403`
(`"Você não possui permissão para essa operação."`); `409` (`"Esse jogo já está cadastrado."`).

### `PUT /api/games/<id>` (admin)

Mesmo corpo do `POST`; substitui todos os campos. `200` com o `Game` atualizado, ou `400`, `401`,
`403`, `404`, `409`.

### `DELETE /api/games/<id>` (admin)

```json
// 200
{ "message": "Jogo removido com sucesso." }
```

Também remove o jogo das bibliotecas e apaga as avaliações dele. Erros: `401`, `403`, `404`.

### `GET /api/games/external/search?q=hollow knight` (admin)

Busca na API RAWG (até 10 resultados). Não grava nada.

```json
// 200
{
  "count": 1,
  "results": [
    {
      "rawg_id": 9767,
      "name": "Hollow Knight",
      "released": "2017-02-23",
      "cover_url": "https://media.rawg.io/...",
      "rating": 4.41,
      "genres": ["Action", "Indie", "Platformer"],
      "platforms": ["PC", "Nintendo Switch", "PlayStation 4"]
    }
  ]
}
```

Erros: `400` (termo vazio), `401`, `403`, `502` (RAWG fora do ar), `503` (`RAWG_API_KEY` não configurada).

### `POST /api/games/external/import/<rawg_id>` (admin)

Busca os detalhes do jogo na RAWG, converte com o `RawgMapper` e grava no catálogo. Gêneros e
plataformas sem equivalente nos enums do Arcadia são ignorados.

```json
// 201
{
  "message": "Jogo importado com sucesso.",
  "game": { "id": 1, "name": "Hollow Knight", "...": "objeto Game completo" }
}
```

Erros: `400` (a RAWG não informa desenvolvedora ou data de lançamento), `401`, `403`, `409` (já está
no catálogo), `502`, `503`.

---

## Biblioteca (`/api/library`)

Todas as rotas exigem login. A biblioteca é criada automaticamente ao adicionar o primeiro jogo; antes
disso, as consultas respondem `404` (`"Biblioteca não encontrada."`).

### Objeto `LibraryItem`

```json
{
  "id": 1,
  "game_id": 1,
  "status": "playing",
  "hours_played": 12.5,
  "note": "Falta o último chefe",
  "added_at": "2026-12-07T23:59:46.924876+00:00"
}
```

### `GET /api/library`

`200` com uma lista de `LibraryItem`. Os itens trazem `game_id`; os dados do jogo vêm de
`/api/games/<id>`.

### `POST /api/library`

```json
{ "game_id": 1 }
```

`201` com o `LibraryItem` criado (status inicial `backlog`, 0 horas). Erros: `400` (sem `game_id`, ou
jogo já está na biblioteca), `404` (jogo não existe).

### `DELETE /api/library/<game_id>`

```json
// 200
{ "message": "Jogo removido da biblioteca." }
```

### `PATCH /api/library/<game_id>/status`

```json
{ "status": "completed" }
```

`200` com o `LibraryItem` atualizado. Erros: `400` (`"Status inválido."`), `404`.

### `PATCH /api/library/<game_id>/hours`

**Soma** horas ao total já registrado (não substitui).

```json
{ "hours": 12.5 }
```

`200` com o `LibraryItem` atualizado. Erros: `400` (horas devem ser um número maior que zero), `404`.

### `PATCH /api/library/<game_id>/note`

```json
{ "note": "Falta o último chefe" }
```

Use `"note": null` ou `""` para apagar a anotação. `200` com o `LibraryItem` atualizado.

### `GET /api/library/status/<status>`

Exemplo: `/api/library/status/playing`. `200` com uma lista de `LibraryItem`, ou `400`
(`"Status inválido."`).

### `GET /api/library/stats`

```json
// 200
{
  "total_games": 1,
  "total_hours": 12.5,
  "games_by_status": {
    "backlog": 0,
    "playing": 1,
    "completed": 0,
    "abandoned": 0
  }
}
```

---

## Avaliações (`/api/reviews`)

### Objeto `Review`

```json
{
  "id": 1,
  "user_id": 2,
  "game_id": 1,
  "score": 9,
  "text": "Excelente!",
  "created_at": "2026-12-07T23:59:46.950816+00:00",
  "updated_at": "2026-12-07T23:59:46.950816+00:00"
}
```

### `GET /api/reviews/game/<game_id>`

`200` com uma lista de `Review`, ou `404` se o jogo não existir.

### `GET /api/reviews/game/<game_id>/average`

```json
// 200
{ "game_id": 1, "average": 9.0 }
```

Sem avaliações, `average` é `0.0`. Erro: `404` se o jogo não existir.

### `POST /api/reviews/game/<game_id>`

```json
{ "score": 9, "text": "Excelente!" }
```

`score` é obrigatório: inteiro de 1 a 10. `text` é opcional. `201` com a `Review` criada. Erros:
`400` (nota inválida), `404` (jogo não existe), `409` (`"Você já avaliou este jogo."`; cada usuário
avalia um jogo uma vez).

### `GET /api/reviews/<id>`

`200` com uma `Review`, ou `404`.

### `PUT /api/reviews/<id>`

Mesmo corpo do `POST`. Só o autor pode editar. `200` com a `Review` atualizada (`updated_at` muda).
Erros: `400`, `403` (`"Você não pode editar esta avaliação."`), `404`.

### `DELETE /api/reviews/<id>`

```json
// 200
{ "message": "Avaliação removida com sucesso." }
```

Só o autor pode remover. Erros: `403`, `404`.

### `GET /api/reviews/my`

`200` com a lista de `Review` da conta logada.
