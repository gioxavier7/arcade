import argparse
import sys
from getpass import getpass
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

# O Config lê as variáveis na importação: o .env precisa ser carregado antes
load_dotenv(PROJECT_ROOT / ".env")

from werkzeug.security import generate_password_hash  # noqa: E402

from app import create_app  # noqa: E402
from app.domain.entities.admin_user import AdminUser  # noqa: E402
from app.domain.exceptions.domain_exceptions import (  # noqa: E402
    DuplicateError,
    ValidationError,
)
from app.persistence.database import db  # noqa: E402
from app.repositories.user_repository import UserRepository  # noqa: E402

MIN_PASSWORD_LENGTH = 8


def describe_database() -> str:
    url = db.engine.url
    return f"{url.get_backend_name()} ({url.database})"


def confirm(question: str) -> bool:
    return input(f"{question} [s/N]: ").strip().lower() in {"s", "sim"}


def create_admin(repository: UserRepository) -> int:
    name = input("Nome do administrador: ").strip()
    email = input("E-mail do administrador: ").strip().lower()

    if repository.find_by_email(email):
        print(
            "Já existe uma conta com esse e-mail. "
            f"Para torná-la administradora, use: --promote {email}"
        )
        return 1

    password = getpass(f"Senha (mínimo {MIN_PASSWORD_LENGTH} caracteres): ")

    if len(password) < MIN_PASSWORD_LENGTH:
        print(f"A senha precisa ter pelo menos {MIN_PASSWORD_LENGTH} caracteres.")
        return 1

    if getpass("Confirme a senha: ") != password:
        print("As senhas não conferem.")
        return 1

    try:
        admin = repository.save(AdminUser(
            name=name,
            email=email,
            password_hash=generate_password_hash(password),
        ))
    except (ValidationError, DuplicateError) as error:
        print(error)
        return 1

    print(f"Administrador {admin.email} criado com sucesso (id {admin.id}).")
    return 0


def promote_admin(repository: UserRepository, email: str) -> int:
    user = repository.find_by_email(email)

    if user is None:
        print("Nenhuma conta encontrada com esse e-mail.")
        return 1

    if isinstance(user, AdminUser):
        print(f"{user.email} já é administrador.")
        return 0

    if not user.is_active:
        print("Essa conta está desativada e não pode ser promovida.")
        return 1

    if not confirm(f"Promover {user.name} <{user.email}> a administrador?"):
        print("Operação cancelada.")
        return 1

    # Mesma linha no banco (mesmo id, senha e data de criação); só o tipo muda
    admin = AdminUser(
        name=user.name,
        email=user.email,
        password_hash=user.password_hash,
    )
    admin.id = user.id
    admin.created_at = user.created_at
    admin.is_active = user.is_active

    repository.save(admin)

    print(
        f"{admin.email} agora é administrador. "
        "Se a conta estiver logada, a permissão já vale na próxima requisição."
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Cria ou promove uma conta administradora do Arcadia."
    )
    parser.add_argument(
        "--promote",
        metavar="EMAIL",
        help="promove a administradora uma conta já cadastrada",
    )
    args = parser.parse_args()

    app = create_app()

    with app.app_context():
        print(f"Banco de dados: {describe_database()}")
        repository = UserRepository()

        if args.promote:
            return promote_admin(repository, args.promote.strip().lower())

        return create_admin(repository)


if __name__ == "__main__":
    sys.exit(main())
