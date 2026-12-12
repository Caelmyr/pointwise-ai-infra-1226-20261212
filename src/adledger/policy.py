"""Fixed late-shard budget release policy.

The ledger implements exactly one strategy so callers cannot pick different
consistency rules per request. Under ``deadline-voucher`` the evidence already
received (for example click/view while exchange is late) immediately funds a
provisional budget voucher that:

* allocates the whole campaign budget from the current channel credit using
  the same largest-remainder rule as a complete release, so channel amounts
  always sum to the campaign budget;
* names every missing shard in ``pending_shards`` and is marked
  ``provisional``;
* is superseded by a fresh release once the late shard arrives and the
  evidence snapshot becomes complete.
"""

LATE_SHARD_POLICY = "deadline-voucher"
COMPLETE_SCOPE = "complete"
PROVISIONAL_SCOPE = "provisional"
SCOPES = (COMPLETE_SCOPE, PROVISIONAL_SCOPE)


def scope_for(coverage):
    """Return the voucher scope dictated by snapshot coverage."""
    return COMPLETE_SCOPE if coverage["ready"] else PROVISIONAL_SCOPE
