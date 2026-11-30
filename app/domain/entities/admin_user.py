from app.domain.entities.user import User


class AdminUser(User):
    # representa um usuário admin

    ALLOWED_RESOURCES = {
        "catalog",
        "library",
        "reviews",
        "admin"
    }

    def access_resource(self, resource: str) -> bool:
        if not self.is_active:
            return False

        return resource in self.ALLOWED_RESOURCES
