from app.domain.entities.user import User


class RegularUser(User):
    # representa um usuário comum

    ALLOWED_RESOURCES = {
        "catalog",
        "library",
        "reviews"
    }

    def access_resource(self, resource: str) -> bool:
        if not self.is_active:
            return False

        return resource in self.ALLOWED_RESOURCES
