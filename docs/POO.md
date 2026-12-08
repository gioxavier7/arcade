# Programação Orientada a Objetos no Arcadia

Este documento mostra onde e como os conceitos de POO aparecem no projeto, com trechos do código.
As regras de negócio ficam nas classes do domínio (`app/domain`), que não dependem de Flask nem de banco
de dados. Por isso elas podem ser testadas isoladamente, sem banco e sem servidor (`tests/unit`).

## Diagrama de classes (domínio)

```mermaid
classDiagram
    direction LR

    class User {
        <<abstract>>
        +id: int
        +name: str
        +email: str
        +password_hash: str
        +created_at: datetime
        +is_active: bool
        +change_name(new_name)
        +change_email(new_email)
        +change_password(new_password_hash)
        +deactivate()
        +access_resource(resource)* bool
    }
    class RegularUser {
        +ALLOWED_RESOURCES$
        +access_resource(resource) bool
    }
    class AdminUser {
        +ALLOWED_RESOURCES$
        +access_resource(resource) bool
    }
    User <|-- RegularUser
    User <|-- AdminUser

    class Game {
        +id: int
        +name: str
        +description: str
        +developer: str
        +release_date: date
        +cover_url: str
        +genres: list~Genre~
        +platforms: list~Platform~
        +add_genre(genre)
        +remove_genre(genre)
        +add_platform(platform)
        +remove_platform(platform)
        +get_details() dict
        -_validate_required_fields(name, developer)$
    }

    class Library {
        +id: int
        +user_id: int
        +items: list~LibraryItem~
        +add_game(item)
        +remove_game(game_id)
        +find_game(game_id) LibraryItem
        +list_games() list
        +filter_by_status(status) list
        +calculate_total_hours() float
        +count_by_status() dict
    }
    class LibraryItem {
        +game_id: int
        +status: GameStatus
        +hours_played: float
        +note: str
        +added_at: datetime
        +change_status(new_status)
        +register_hours(hours)
        +update_note(new_note)
        +validate_hours(hours)$
    }
    Library "1" *-- "0..*" LibraryItem : contém

    class Review {
        +user_id: int
        +game_id: int
        +score: int
        +text: str
        +created_at: datetime
        +updated_at: datetime
        +change_score(new_score)
        +edit_text(new_text)
        +validate_score(score)$
    }

    class Genre {
        <<enumeration>>
    }
    class Platform {
        <<enumeration>>
    }
    class GameStatus {
        <<enumeration>>
        BACKLOG
        PLAYING
        COMPLETED
        ABANDONED
    }
    Game o-- Genre
    Game o-- Platform
    LibraryItem --> GameStatus

    User "1" .. "0..1" Library : user_id
    LibraryItem ..> Game : game_id
    Review ..> User : user_id
    Review ..> Game : game_id
```

```mermaid
classDiagram
    direction LR

    class Repository {
        <<abstract>>
        +save(entity)*
        +find_by_id(entity_id)*
        +list_all()*
        +delete(entity)*
    }
    Repository <|-- UserRepository
    Repository <|-- GameRepository
    Repository <|-- LibraryRepository
    Repository <|-- ReviewRepository

    class ArcadiaError
    Exception <|-- ArcadiaError
    ArcadiaError <|-- ValidationError
    ArcadiaError <|-- NotFoundError
    ArcadiaError <|-- DuplicateError
    ArcadiaError <|-- PermissionError
    ArcadiaError <|-- AuthenticationError
    ArcadiaError <|-- ServiceUnavailableError

    class CatalogService {
        -game_repository
        -rawg_client
    }
    CatalogService --> GameRepository
    CatalogService --> RawgClient
    CatalogService ..> RawgMapper
    LibraryService --> LibraryRepository
    LibraryService --> GameRepository
    ReviewService --> ReviewRepository
    ReviewService --> GameRepository
    AuthService --> UserRepository
```

## Os quatro pilares

### 1. Abstração

Abstrair é expor **o que** um objeto faz e esconder **como**. O projeto usa classes abstratas
(`abc.ABC`) para definir contratos que as subclasses são obrigadas a cumprir.

**`User` é abstrata** (`app/domain/entities/user.py`). Ela reúne o que todo usuário tem (nome, e-mail,
senha, situação da conta) e declara um método abstrato: cada tipo de usuário decide o que pode acessar.

```python
class User(ABC):
    @abstractmethod
    def access_resource(self, resource: str) -> bool:
        pass
```

Não é possível instanciar `User` diretamente; só `RegularUser` ou `AdminUser`.

**`Repository` é abstrata** (`app/repositories/repository.py`). Ela define o contrato de persistência
sem dizer qual banco é usado:

```python
class Repository(ABC):
    @abstractmethod
    def save(self, entity): ...
    @abstractmethod
    def find_by_id(self, entity_id): ...
    @abstractmethod
    def list_all(self): ...
    @abstractmethod
    def delete(self, entity): ...
```

Os **serviços** são outra abstração: a rota chama `catalog_service.import_external_game(user, rawg_id)`
sem saber que, por trás, há uma chamada HTTP à RAWG, uma conversão de dados e uma gravação no banco.

### 2. Encapsulamento

Encapsular é proteger o estado do objeto, permitindo alterá-lo só por métodos que garantem que ele
continue válido. No Arcadia, **um objeto nunca existe em estado inválido**: o construtor valida os
dados, e as alterações passam por métodos que revalidam.

- **`LibraryItem.register_hours`** não deixa as horas jogadas diminuírem nem receberem valores
  absurdos:

  ```python
  def register_hours(self, hours: float) -> None:
      self.validate_hours(hours)          # rejeita negativos, infinito, NaN e booleanos
      if hours <= 0:
          raise ValidationError("As horas registradas devem ser maiores que zero.")
      self.hours_played += hours
  ```

- **`Review.change_score`** valida a nota (inteiro de 1 a 10) e atualiza `updated_at`
  automaticamente, para quem chama não esquecer disso.
- **`Game.add_genre`** só aceita membros do enum `Genre` e impede gêneros repetidos.
- **`Library.list_games`** devolve uma **cópia** da lista (`self.items.copy()`). Quem recebe não
  consegue adicionar ou remover itens por fora, o que pularia a verificação de duplicidade de
  `add_game`.
- **Métodos internos** usam o prefixo `_`, que em Python indica "uso interno":
  `Game._validate_required_fields`, `Review._validate_id`, `CatalogService._check_admin_permission`,
  `CatalogService._get_rawg_client`.
- **A senha nunca é guardada em texto**: a entidade só conhece `password_hash`.

> Python não tem modificadores `private`/`public` como Java. O encapsulamento aqui vem de duas coisas:
> da convenção `_` e de concentrar toda alteração de estado em métodos com validação.

### 3. Herança

Herança permite que uma classe reaproveite e especialize outra.

- **Usuários:** `RegularUser` e `AdminUser` herdam de `User` os atributos, as validações do construtor
  e os métodos `change_name`, `change_email`, `change_password` e `deactivate`. Cada uma só acrescenta
  o que é específico: o conjunto de recursos permitidos.

  ```python
  class RegularUser(User):
      ALLOWED_RESOURCES = {"catalog", "library", "reviews"}

  class AdminUser(User):
      ALLOWED_RESOURCES = {"catalog", "library", "reviews", "admin"}
  ```

- **Repositórios:** `UserRepository`, `GameRepository`, `LibraryRepository` e `ReviewRepository`
  herdam de `Repository` e implementam o contrato para a sua entidade. `GameRepository` também
  acrescenta consultas próprias (`search_by_name`, `filter_by_genre`, `filter_by_platform`).
- **Exceções:** todas as exceções do domínio herdam de `ArcadiaError`, que herda de `Exception`
  (`app/domain/exceptions/domain_exceptions.py`). Isso cria uma linguagem de erros do próprio sistema
  (`ValidationError`, `NotFoundError`, `DuplicateError`, `PermissionError`, `AuthenticationError`,
  `ServiceUnavailableError`), independente do Flask.
- **Enums:** `Genre`, `Platform` e `GameStatus` herdam de `StrEnum`. Cada membro é ao mesmo tempo
  enum e texto, o que facilita converter para JSON e para o banco.

### 4. Polimorfismo

Polimorfismo é tratar objetos diferentes pela mesma interface, e cada um responde do seu jeito.

- **`access_resource`:** os serviços verificam permissões sem perguntar o tipo do usuário. A mesma
  chamada tem resultados diferentes conforme o objeto:

  ```python
  # CatalogService._check_admin_permission
  if not user.access_resource("admin"):
      raise PermissionError("Você não possui permissão para essa operação.")
  ```

  Com um `AdminUser`, a chamada retorna `True`; com um `RegularUser`, retorna `False`. Para criar um
  novo perfil (por exemplo, um moderador), bastaria uma nova subclasse de `User`, sem mudar os
  serviços.

- **Reconstrução do tipo certo:** `UserRepository._to_domain` lê a coluna `user_type` e devolve um
  `AdminUser` ou um `RegularUser`. O resto do sistema recebe um `User` e usa o comportamento correto
  sem nenhum `if` sobre o tipo.
- **Repositórios intercambiáveis:** os serviços dependem da interface de `Repository`. Nos testes de
  serviço (`tests/services`), os repositórios reais são trocados por objetos `Mock`, e o serviço
  funciona igual.
- **Exceções por tipo:** as rotas capturam a exceção pela classe e escolhem o código HTTP. Por exemplo,
  `ValidationError` vira 400, `PermissionError` vira 403 e `NotFoundError` vira 404.

## Outros conceitos de POO aplicados

| Conceito | Onde |
|---|---|
| **Composição** | `Library` contém e gerencia seus `LibraryItem`. O item só é adicionado, buscado ou removido pela biblioteca, que garante que não haja jogo repetido. |
| **Agregação** | `Game` mantém listas de `Genre` e `Platform`, valores que existem independentemente do jogo. |
| **Associação por identificador** | `Review` e `LibraryItem` guardam `game_id`/`user_id`, sem carregar o objeto inteiro. Isso mantém o domínio leve e desacoplado. |
| **Injeção de dependência** | Os serviços recebem os repositórios pelo construtor: `CatalogService(game_repository, rawg_client=None)`. Assim os testes passam dublês (`Mock`) no lugar do banco e da RAWG. |
| **Atributos de classe** | `ALLOWED_RESOURCES` é compartilhado por todas as instâncias de cada tipo de usuário. |
| **Métodos estáticos e de classe** | Validações que não dependem da instância (`LibraryItem.validate_hours`, `Review.validate_score`) são `@staticmethod`; o `RawgMapper` usa `@classmethod` com tabelas de conversão como atributos de classe. |
| **Enumerações** | `Genre`, `Platform` e `GameStatus` restringem os valores possíveis em vez de usar textos soltos. |
| **Exceções personalizadas** | Hierarquia própria (`ArcadiaError`) em vez de erros genéricos. |

## Padrões de projeto

- **Repository:** isola o acesso ao banco. As entidades do domínio (`Game`) são diferentes dos modelos
  do SQLAlchemy (`GameModel`), e o repositório converte entre eles (`_to_domain`). Dá para trocar o
  banco (SQLite nos testes, PostgreSQL em produção) sem tocar no domínio.
- **Service Layer:** cada caso de uso fica num serviço (`AuthService`, `CatalogService`,
  `LibraryService`, `ReviewService`), que coordena entidades e repositórios e aplica as permissões.
- **Adapter/Mapper:** `RawgClient` encapsula a comunicação HTTP com a RAWG, e `RawgMapper` converte o
  formato externo em uma entidade `Game`. Assim a API externa não "vaza" para o domínio.
- **Application Factory:** `create_app()` (`app/__init__.py`) monta a aplicação com a configuração
  recebida, o que permite criar instâncias isoladas para cada teste.

## Responsabilidade de cada camada

```
Rota (routes/)           Recebe HTTP, lê JSON, chama o serviço, traduz exceções em códigos HTTP
   ↓
Serviço (services/)      Aplica regras de negócio e permissões; coordena entidades e repositórios
   ↓
Entidade (domain/)       Garante as próprias invariantes (dados sempre válidos)
   ↓
Repositório              Converte entidade ↔ modelo e persiste no banco
```

Cada camada depende só da camada de baixo. O domínio não conhece nenhuma das outras. É por isso que
os testes das entidades em `tests/unit` não precisam de banco nem de servidor.
