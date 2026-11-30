from pathlib import Path
import unittest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from app.db.database import Base, project_root
from app.db.models import Exhibit, Localization, AudioMedia, SupportedLanguage
from app.db.seed import seed_database


class DatabaseSetupTests(unittest.TestCase):
    def test_checkout_and_container_layouts_resolve_without_parent_index_errors(self):
        self.assertEqual(project_root(Path('/app')), Path('/app'))
        self.assertEqual(project_root(Path('/workspace/services/ai-pipeline-service')), Path('/workspace'))

    def test_fresh_seed_is_complete_and_idempotent(self):
        # An isolated test database only; application startup always uses SQL Server.
        engine = create_engine('sqlite:///:memory:')
        try:
            Base.metadata.create_all(engine)
            with Session(engine) as db:
                seed_database(db)
                initial_ids = {item.id for item in db.query(Localization)}
                seed_database(db)
                self.assertEqual(db.query(Exhibit).count(), 5)
                self.assertEqual(db.query(SupportedLanguage).count(), 16)
                self.assertEqual(db.query(Localization).count(), 80)
                self.assertEqual(db.query(AudioMedia).filter_by(status='pending').count(), 80)
                self.assertEqual(initial_ids, {item.id for item in db.query(Localization)})
        finally:
            engine.dispose()


if __name__ == '__main__':
    unittest.main()
