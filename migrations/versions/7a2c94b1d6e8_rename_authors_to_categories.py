"""Rename the category table and clarify category columns.

Revision ID: 7a2c94b1d6e8
Revises: ef35c3852d25
Create Date: 2026-11-27
"""
from alembic import op
import sqlalchemy as sa


revision = "7a2c94b1d6e8"
down_revision = "ef35c3852d25"
branch_labels = None
depends_on = None


def upgrade():
    op.drop_constraint(
        "Book_Category_ibfk_2", "Book_Category", type_="foreignkey"
    )
    op.rename_table("Authors", "Categories")

    with op.batch_alter_table("Categories") as batch_op:
        batch_op.alter_column(
            "Category",
            new_column_name="CategoryName",
            existing_type=sa.String(length=100),
            nullable=False,
        )

    with op.batch_alter_table("Book_Category") as batch_op:
        batch_op.alter_column(
            "Category",
            new_column_name="CategoryID",
            existing_type=sa.Integer(),
            nullable=False,
        )

    op.create_foreign_key(
        "Book_Category_ibfk_2",
        "Book_Category",
        "Categories",
        ["CategoryID"],
        ["CategoryID"],
    )


def downgrade():
    op.drop_constraint(
        "Book_Category_ibfk_2", "Book_Category", type_="foreignkey"
    )

    with op.batch_alter_table("Book_Category") as batch_op:
        batch_op.alter_column(
            "CategoryID",
            new_column_name="Category",
            existing_type=sa.Integer(),
            nullable=False,
        )

    with op.batch_alter_table("Categories") as batch_op:
        batch_op.alter_column(
            "CategoryName",
            new_column_name="Category",
            existing_type=sa.String(length=100),
            nullable=False,
        )

    op.rename_table("Categories", "Authors")
    op.create_foreign_key(
        "Book_Category_ibfk_2",
        "Book_Category",
        "Authors",
        ["Category"],
        ["CategoryID"],
    )
