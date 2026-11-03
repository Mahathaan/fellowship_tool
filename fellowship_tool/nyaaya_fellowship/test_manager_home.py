"""The manager's home. Reads only; nothing is saved."""

from frappe.tests.utils import FrappeTestCase

from fellowship_tool.nyaaya_fellowship.pwa import _team, dashboard
from fellowship_tool.nyaaya_fellowship.setup import FELLOW_ROLE, IT_ROLE


class TestManagerHome(FrappeTestCase):
	def test_dashboard_has_team_view(self):
		# Administrator counts as IT, who sees every fellow.
		out = dashboard()
		self.assertIn("validations_waiting", out["stats"])
		self.assertGreaterEqual(out["stats"]["validations_waiting"], len(out["pending_validations"]))
		self.assertIn("hearings_week", out)
		self.assertIn("fellows", out["team"])

	def test_inactive_first_never_then_longest(self):
		inactive = _team(IT_ROLE)["inactive"]
		days = [r["days"] for r in inactive]
		nones = [d for d in days if d is None]
		self.assertEqual(days[: len(nones)], nones)
		rest = [d for d in days if d is not None]
		self.assertEqual(rest, sorted(rest, reverse=True))

	def test_fellows_get_no_team(self):
		self.assertEqual(_team(FELLOW_ROLE), {"fellows": 0, "inactive": []})
