from sqlalchemy.orm import configure_mappers

from src.models import Company, Role, User


def test_company_users_relationship():
    configure_mappers()
    assert "users" in Company.__mapper__.relationships
    relationship = Company.__mapper__.relationships["users"]
    assert relationship.mapper.class_ is User
    assert relationship.back_populates == "company"


def test_role_users_relationship():
    configure_mappers()
    assert "users" in Role.__mapper__.relationships
    relationship = Role.__mapper__.relationships["users"]
    assert relationship.mapper.class_ is User
    assert relationship.back_populates == "role"


def test_user_company_and_role_relationships():
    configure_mappers()
    assert "company" in User.__mapper__.relationships
    assert User.__mapper__.relationships["company"].back_populates == "users"
    assert "role" in User.__mapper__.relationships
    assert User.__mapper__.relationships["role"].back_populates == "users"
