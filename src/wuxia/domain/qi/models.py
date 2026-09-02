"""
Deprecated — superseded by Sect aggregate.

Qi state (qi_current, qi_lifetime_total, qi_last_updated) is now
embedded on wuxia.domain.sect.models.Sect.

Mutations:
    sect.add_qi(amount)
    sect.spend_qi(amount)
    sect.apply_decay(elapsed_seconds)

This file is retained so existing Alembic revisions that referenced
QiPool do not fail on import.
"""
