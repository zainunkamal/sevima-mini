"""create krs tables

Revision ID: 20261220_0003
Revises: 20261114_0002
Create Date: 2026-12-20 10:30:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "20261220_0003"
down_revision: Union[str, None] = "20261114_0002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 0. Pastikan PRAGMA foreign_keys aktif di level koneksi SQLite
    bind = op.get_bind()
    if bind.dialect.name == "sqlite":
        op.execute(sa.text("PRAGMA foreign_keys = ON;"))

    # 1. Tabel parent: mata_kuliah
    op.create_table(
        "mata_kuliah",
        sa.Column("kode_mk", sa.String(length=10), nullable=False),
        sa.Column("nama", sa.String(length=100), nullable=False),
        sa.Column("sks", sa.Integer(), nullable=False),
        sa.Column("hari", sa.Integer(), nullable=False),
        sa.Column("jam_mulai", sa.Time(), nullable=False),
        sa.Column("jam_selesai", sa.Time(), nullable=False),
        sa.PrimaryKeyConstraint("kode_mk", name=op.f("pk_mata_kuliah")),
        sa.CheckConstraint("sks BETWEEN 1 AND 4", name=op.f("ck_mata_kuliah_sks")),
        sa.CheckConstraint("hari BETWEEN 1 AND 6", name=op.f("ck_mata_kuliah_hari")),
        sa.CheckConstraint("jam_mulai < jam_selesai", name=op.f("ck_mata_kuliah_jam")),
    )

    # 2. Tabel referensi: skala_nilai
    op.create_table(
        "skala_nilai",
        sa.Column("huruf", sa.String(length=2), nullable=False),
        sa.Column("bobot", sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint("huruf", name=op.f("pk_skala_nilai")),
        sa.CheckConstraint("bobot BETWEEN 0 AND 4", name=op.f("ck_skala_nilai_bobot")),
    )

    # 3. Tabel asosiasi self-referencing: prerequisite (bergantung pada mata_kuliah)
    op.create_table(
        "prerequisite",
        sa.Column("kode_mk", sa.String(length=10), nullable=False),
        sa.Column("kode_prasyarat", sa.String(length=10), nullable=False),
        sa.ForeignKeyConstraint(
            ["kode_mk"],
            ["mata_kuliah.kode_mk"],
            name=op.f("fk_prerequisite_kode_mk"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["kode_prasyarat"],
            ["mata_kuliah.kode_mk"],
            name=op.f("fk_prerequisite_kode_prasyarat"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("kode_mk", "kode_prasyarat", name=op.f("pk_prerequisite")),
        sa.CheckConstraint("kode_mk <> kode_prasyarat", name=op.f("ck_prerequisite_no_self")),
    )

    # 4. Tabel header KRS: krs (bergantung pada calon_mahasiswa.nim)
    op.create_table(
        "krs",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("nim", sa.String(length=20), nullable=False),
        sa.Column("semester", sa.String(length=5), nullable=False),
        sa.Column("status", sa.String(length=20), server_default="draft", nullable=False),
        sa.Column("dosen_pa", sa.String(length=20), nullable=True),
        sa.ForeignKeyConstraint(
            ["nim"],
            ["calon_mahasiswa.nim"],
            name=op.f("fk_krs_nim"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_krs")),
        sa.UniqueConstraint("nim", "semester", name=op.f("uq_krs_nim_semester")),
        sa.CheckConstraint(
            "status IN ('draft', 'submitted', 'approved', 'revision')",
            name=op.f("ck_krs_status"),
        ),
    )
    op.create_index(op.f("ix_krs_nim"), "krs", ["nim"], unique=False)

    # 5. Tabel detail KRS: krs_detail (bergantung pada krs.id & mata_kuliah.kode_mk)
    op.create_table(
        "krs_detail",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("krs_id", sa.Integer(), nullable=False),
        sa.Column("kode_mk", sa.String(length=10), nullable=False),
        sa.Column("nilai", sa.String(length=2), nullable=True),
        sa.ForeignKeyConstraint(
            ["krs_id"],
            ["krs.id"],
            name=op.f("fk_krs_detail_krs_id"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["kode_mk"],
            ["mata_kuliah.kode_mk"],
            name=op.f("fk_krs_detail_kode_mk"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_krs_detail")),
        sa.UniqueConstraint("krs_id", "kode_mk", name=op.f("uq_krs_detail_krs_mk")),
    )
    op.create_index(op.f("ix_krs_detail_krs_id"), "krs_detail", ["krs_id"], unique=False)
    op.create_index(op.f("ix_krs_detail_kode_mk"), "krs_detail", ["kode_mk"], unique=False)


def downgrade() -> None:
    # 0. Pastikan PRAGMA foreign_keys aktif di level koneksi SQLite
    bind = op.get_bind()
    if bind.dialect.name == "sqlite":
        op.execute(sa.text("PRAGMA foreign_keys = ON;"))

    # Urutan drop memperhatikan dependensi FK (child terlebih dahulu, parent terakhir).
    # Menggunakan op.drop_table() langsung (tanpa drop_index terpisah pada kolom FK)
    # agar aman di MySQL InnoDB maupun SQLite.

    # 1. Hapus krs_detail (merujuk ke krs dan mata_kuliah)
    op.drop_table("krs_detail")

    # 2. Hapus krs (merujuk ke calon_mahasiswa)
    op.drop_table("krs")

    # 3. Hapus prerequisite (merujuk ke mata_kuliah)
    op.drop_table("prerequisite")

    # 4. Hapus skala_nilai (tabel referensi independen)
    op.drop_table("skala_nilai")

    # 5. Hapus mata_kuliah terakhir (parent dari prerequisite dan krs_detail)
    op.drop_table("mata_kuliah")
