"""
Repository for per-student attributes of content elements.
"""

from datetime import datetime
from typing import Any, Dict, List, Optional

from artificial_u.models.database import StudentContentAttributeModel
from artificial_u.models.repositories.base import BaseRepository

TARGET_LECTURE = "lecture"
ATTRIBUTE_LISTEN = "listen"


class StudentContentAttributeRepository(BaseRepository):
    """Read and write qualities that relate a student to a content element."""

    def list_for_targets(
        self,
        student_id: int,
        target_type: str,
        attribute: str,
        target_ids: List[int],
    ) -> List[StudentContentAttributeModel]:
        """Return stored attributes for the given targets. Missing targets are omitted."""
        if not target_ids:
            return []
        with self.get_session() as session:
            rows = (
                session.query(StudentContentAttributeModel)
                .filter(
                    StudentContentAttributeModel.student_id == student_id,
                    StudentContentAttributeModel.target_type == target_type,
                    StudentContentAttributeModel.attribute == attribute,
                    StudentContentAttributeModel.target_id.in_(target_ids),
                )
                .all()
            )
            # Detach values the caller needs after the session closes.
            session.expunge_all()
            return rows

    def get(
        self,
        student_id: int,
        target_type: str,
        target_id: int,
        attribute: str,
    ) -> Optional[StudentContentAttributeModel]:
        """Return one attribute row, or None."""
        with self.get_session() as session:
            row = (
                session.query(StudentContentAttributeModel)
                .filter_by(
                    student_id=student_id,
                    target_type=target_type,
                    target_id=target_id,
                    attribute=attribute,
                )
                .first()
            )
            if row is not None:
                session.expunge(row)
            return row

    def upsert(
        self,
        student_id: int,
        target_type: str,
        target_id: int,
        attribute: str,
        value: str,
        details: Optional[Dict[str, Any]] = None,
    ) -> StudentContentAttributeModel:
        """Create or replace one attribute row and return it."""
        with self.get_session() as session:
            row = (
                session.query(StudentContentAttributeModel)
                .filter_by(
                    student_id=student_id,
                    target_type=target_type,
                    target_id=target_id,
                    attribute=attribute,
                )
                .first()
            )
            now = datetime.now()
            if row is None:
                row = StudentContentAttributeModel(
                    student_id=student_id,
                    target_type=target_type,
                    target_id=target_id,
                    attribute=attribute,
                    value=value,
                    details=details,
                    created_at=now,
                    updated_at=now,
                )
                session.add(row)
            else:
                row.value = value
                row.details = details
                row.updated_at = now
            session.commit()
            session.refresh(row)
            session.expunge(row)
            return row

    def delete(
        self,
        student_id: int,
        target_type: str,
        target_id: int,
        attribute: str,
    ) -> bool:
        """Delete one attribute row. Returns True when a row was removed."""
        with self.get_session() as session:
            deleted = (
                session.query(StudentContentAttributeModel)
                .filter_by(
                    student_id=student_id,
                    target_type=target_type,
                    target_id=target_id,
                    attribute=attribute,
                )
                .delete()
            )
            session.commit()
            return deleted > 0

    def delete_for_targets(self, target_type: str, target_ids: List[int]) -> int:
        """Delete every attribute row for the given content elements."""
        if not target_ids:
            return 0
        with self.get_session() as session:
            deleted = (
                session.query(StudentContentAttributeModel)
                .filter(
                    StudentContentAttributeModel.target_type == target_type,
                    StudentContentAttributeModel.target_id.in_(target_ids),
                )
                .delete(synchronize_session=False)
            )
            session.commit()
            return deleted
