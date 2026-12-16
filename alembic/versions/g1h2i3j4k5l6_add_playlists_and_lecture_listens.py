"""Add playlists, playlist_items, and lecture_listens tables

Revision ID: g1h2i3j4k5l6
Revises: f0a8f96fcbcd
Create Date: 2026-03-16 00:00:00.000000

"""

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision = "g1h2i3j4k5l6"
down_revision = "f0a8f96fcbcd"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "playlists",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("public_id", sa.String(length=32), nullable=False),
        sa.Column("student_id", sa.Integer(), sa.ForeignKey("students.id"), nullable=False),
        sa.Column("name", sa.String(), nullable=False, server_default="My Playlist"),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("public_id", name="uq_playlists_public_id"),
        sa.UniqueConstraint("student_id", name="uq_playlists_student_id"),
    )

    op.create_table(
        "playlist_items",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column(
            "playlist_id",
            sa.Integer(),
            sa.ForeignKey("playlists.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "lecture_id",
            sa.Integer(),
            sa.ForeignKey("lectures.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("position", sa.Integer(), nullable=False, server_default="0"),
        sa.Column(
            "keep_after_listen",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint(
            "playlist_id",
            "lecture_id",
            name="uq_playlist_items_playlist_lecture",
        ),
    )
    op.create_index(
        "ix_playlist_items_playlist_id",
        "playlist_items",
        ["playlist_id"],
    )
    op.create_index(
        "ix_playlist_items_playlist_position",
        "playlist_items",
        ["playlist_id", "position"],
    )

    op.create_table(
        "lecture_listens",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column(
            "student_id",
            sa.Integer(),
            sa.ForeignKey("students.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "lecture_id",
            sa.Integer(),
            sa.ForeignKey("lectures.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("listened_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint(
            "student_id",
            "lecture_id",
            name="uq_lecture_listens_student_lecture",
        ),
    )
    op.create_index("ix_lecture_listens_student", "lecture_listens", ["student_id"])


def downgrade() -> None:
    op.drop_index("ix_lecture_listens_student", table_name="lecture_listens")
    op.drop_table("lecture_listens")
    op.drop_index("ix_playlist_items_playlist_position", table_name="playlist_items")
    op.drop_index("ix_playlist_items_playlist_id", table_name="playlist_items")
    op.drop_table("playlist_items")
    op.drop_table("playlists")
