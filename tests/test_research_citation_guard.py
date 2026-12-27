import unittest
from src.audit.research_citation_guard import SourceMetadata, verify_research_source_citations

class TestResearchCitationGuard(unittest.TestCase):
    def test_blocks_orphan_source_id_empty_sources_and_stale_sources(self):
        now = 1_700_000_000_000.0
        fresh = {'SRC-1': SourceMetadata('SRC-1', now - 3_600_000.0, 'Q3 Filing')}
        orphan = verify_research_source_citations({'ROE_22pct': 'SRC-1', 'Target_150k': 'SRC-999'}, fresh, now)
        self.assertFalse(orphan.verified)
        self.assertIn('UNGROUNDED_CLAIM_BLOCK', orphan.reason)
        self.assertIn('Target_150k', orphan.ungrounded_claims)

        empty_src = verify_research_source_citations({'ROE_22pct': 'SRC-1'}, {}, now)
        self.assertFalse(empty_src.verified)

        old = {'SRC-OLD': SourceMetadata('SRC-OLD', now - 100 * 3_600_000.0, 'Old Report')}
        stale_res = verify_research_source_citations({'ROE_22pct': 'SRC-OLD'}, old, now, max_source_age_hours=72.0)
        self.assertFalse(stale_res.verified)
        self.assertIn('STALE_RESEARCH_SOURCE_BLOCK', stale_res.reason)

        ok = verify_research_source_citations({'ROE_22pct': 'SRC-1'}, fresh, now)
        self.assertTrue(ok.verified)

if __name__ == '__main__':
    unittest.main()
