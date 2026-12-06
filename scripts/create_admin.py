from getpass import getpass
from app import create_app
from app.repositories.user_repository import UserRepository
from app.domain.entities.admin_user import AdminUser
from werkzeug.security import generate_password_hash

def main():
    app = create_app()

    with app.app_context():
        name = input("Nome do administrador: ").strip()
        email = input("E-mail do administrador: ").strip().lower()
        password = getpass("Senha (mínimo 8 caracteres): ")

        if len(password) < 8:
            print("A senha precisa ter pelo menos 8 caracteres.")
            return

        repository = UserRepository()

        if repository.find_by_email(email):
            print("Já existe uma conta com esse e-mail.")
            return

        admin = AdminUser(
            name=name,
            email=email,
            password_hash=generate_password_hash(password)
        )

        repository.save(admin)

        print(f"Administrador {email} criado com sucesso!")

if __name__ == "__main__":
    main()
