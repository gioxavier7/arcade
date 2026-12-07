# Pendências técnicas

## Backend

### `is_active` não é verificado em biblioteca e avaliações
- **Onde:** `get_current_user()` em `app/routes/library_routes.py` e `app/routes/review_routes.py`.
- **Problema:** buscam o usuário da sessão sem checar `user.is_active`, ao contrário de
  `app/routes/catalog_routes.py` e `/api/auth/me`, que recusam contas desativadas e limpam a sessão.
  O efeito é mitigado porque `User.access_resource()` retorna `False` para inativos (resultando em 403),
  mas a resposta deveria ser 401 com a sessão encerrada, de forma consistente com as demais rotas.
- **Sugestão:** centralizar `get_current_user()` em um único módulo e reutilizar nos blueprints.
- **Status:** registrado para correção posterior (fora do escopo do frontend).

### Erros 500 na integração com a RAWG (`ValueError` não tratado)
- **Onde:** `search_external_games` e `import_external_game` em `app/routes/catalog_routes.py`.
- **Problema:** `RawgMapper.to_game` lança `ValueError` quando o jogo da RAWG não tem desenvolvedora
  ou data de lançamento, e `RawgClient()` lança `ValueError` quando `RAWG_API_KEY` não está configurada.
  As rotas não capturam `ValueError`, então a resposta é um 500 em HTML, em vez de JSON
  (confirmado com simulação, sem chamar a RAWG).
- **Sugestão:** capturar `ValueError` nessas rotas e devolver 400 (dados incompletos) ou 503
  (integração não configurada) com `{"error": ...}`.
- **Mitigação no frontend:** a tela de administração exibe mensagens específicas para esses casos.
- **Status:** registrado para correção posterior.

### `description` ausente em `POST/PUT /api/games`
- **Onde:** `Game.__init__` chama `description.strip()`; as rotas repassam `data.get("description")`.
- **Problema:** um JSON sem `description` gera `AttributeError` (500).
- **Mitigação no frontend:** o formulário sempre envia `description` como texto (vazio se não preenchido).
- **Status:** registrado para correção posterior.

## Sugestões de endpoints (não implementados)

### Ranking de jogos mais bem avaliados
- **Contexto:** a home não exibe "Mais bem avaliados" porque a API só oferece a média por jogo
  (`GET /api/reviews/game/<id>/average`). Calcular o ranking no navegador exigiria uma requisição
  por jogo do catálogo, o que não escala; limitar a amostra tornaria o título enganoso.
- **Sugestão:** `GET /api/reviews/top?limit=10`, retornando `game_id`, `average` e `count`
  (agregação feita no banco, com um mínimo de avaliações para entrar no ranking).
- **Status:** sugestão; não implementado (fora do escopo do frontend).
