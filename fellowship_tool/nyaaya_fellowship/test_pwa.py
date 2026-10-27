"""The eCourts response mapping.

	bench --site samvidhaan.localhost run-tests --module \
		fellowship_tool.nyaaya_fellowship.test_pwa

The payload below has the exact shape the live partner API returns — nesting,
camelCase keys, list parties, coded values resolved through `descriptions.
enumLookup` — with the party names replaced by placeholders, because real case
data about real people does not belong in a repository.

This exists because the first mapping was written from guesswork against an
undocumented API, read `data` instead of `data.courtCaseData`, and so returned
seven empty strings for every real case. Empty strings look exactly like "no
such case", which is what the fellow was told.
"""

import frappe
from frappe.tests.utils import FrappeTestCase

from fellowship_tool.nyaaya_fellowship.pwa import map_ecourts_case

PAYLOAD = {
	"data": {
		"courtCaseData": {
			"caseNumber": "201900001792026",
			"cnr": "KACD220006442026",
			"cnrCourtCode": "KACD22",
			"courtCode": 10,
			"courtName": "PRL.CIVIL JUDGE AND JMFC, CHALLAKERE",
			"caseType": "CRL_MA",
			"caseStatus": "DISPOSED",
			"purpose": "ORDERS",
			"filingNumber": "179/2026",
			"filingDate": "2026-02-21",
			"registrationNumber": "179/2026",
			"nextHearingDate": "2026-03-26",
			"petitioners": ["A. PETITIONER"],
			"respondents": ["THE MUNICIPAL COUNCIL"],
		},
		"entityInfo": {"nextDateOfHearing": "2026-03-26T00:00:00Z"},
		"descriptions": {
			"enumLookup": {
				"courtCode": {"KACD22": "Judicial Magistrate & Civil Judge Court, Challakere, Chitradurga, Karnataka"},
				"caseStatus": {"DISPOSED": "Disposed"},
			}
		},
	},
	"meta": {"request_id": "4000e8e6-0019-8b00-b63f-84710c7967bb"},
}


class TestEcourtsMapping(FrappeTestCase):
	def test_maps_a_real_response(self):
		self.assertEqual(
			map_ecourts_case(PAYLOAD),
			{
				"court_name": "Judicial Magistrate & Civil Judge Court, Challakere, Chitradurga, Karnataka",
				"case_number": "179/2026",
				"date_of_filing": "2026-02-21",
				"case_stage": "ORDERS",
				"next_hearing_date": "2026-03-26",
				"petitioner": "A. PETITIONER",
				"respondent": "THE MUNICIPAL COUNCIL",
			},
		)

	def test_falls_back_when_the_lookup_is_missing(self):
		payload = frappe._dict(PAYLOAD).copy()
		payload["data"] = dict(PAYLOAD["data"], descriptions={})
		mapped = map_ecourts_case(payload)
		self.assertEqual(mapped["court_name"], "PRL.CIVIL JUDGE AND JMFC, CHALLAKERE")

	def test_joins_multiple_parties(self):
		payload = {
			"data": dict(
				PAYLOAD["data"],
				courtCaseData=dict(PAYLOAD["data"]["courtCaseData"], petitioners=["ONE", "TWO"]),
			)
		}
		self.assertEqual(map_ecourts_case(payload)["petitioner"], "ONE, TWO")

	def test_trims_an_iso_timestamp_to_a_date(self):
		case = dict(PAYLOAD["data"]["courtCaseData"])
		del case["nextHearingDate"]
		payload = {"data": dict(PAYLOAD["data"], courtCaseData=case)}
		self.assertEqual(map_ecourts_case(payload)["next_hearing_date"], "2026-03-26")

	def test_unrecognised_shape_raises_instead_of_returning_blanks(self):
		# The original bug: a 200 the mapper could not read became "no details came
		# back", which reads as "this case does not exist".
		with self.assertRaises(frappe.ValidationError):
			map_ecourts_case({"data": {"case": {"court_name": "Some Court"}}})
