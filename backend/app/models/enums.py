import enum


class UserRole(str, enum.Enum):
    admin = "admin"
    member = "member"


class RuleType(str, enum.Enum):
    include = "include"
    required = "required"
    exclude = "exclude"
