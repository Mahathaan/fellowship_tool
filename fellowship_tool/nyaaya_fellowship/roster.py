"""The real fellowship roster: who works where, and every spelling of their name
that appears in the Karnataka reporting forms.

Names in the Google Form responses are typed by hand, so one person shows up as
"DC Manjesha", "DC Manjesha ( Manjesh Mavinakere)" and "Manjesh Mavinakere". The
aliases below are what let an imported row find the right account instead of
creating a second one.

Emails come from the Karnataka invoicing sheet. The Bihar cohort has no email or
mobile on file yet, so those accounts carry a `PLACEHOLDER_DOMAIN` address that
nobody can send to — deliberately unusable, so an unfilled roster row is obvious
rather than silently wrong. `import_forms.report_missing_login_details` lists
them.
"""

from fellowship_tool.nyaaya_fellowship.setup import COORDINATOR_ROLE, FELLOW_ROLE, MANAGER_ROLE

KARNATAKA = "Karnataka"
BIHAR = "Bihar"

# Not a routable domain. An account here cannot receive mail, which is the point:
# it must be replaced with the fellow's real address before they are contacted.
PLACEHOLDER_DOMAIN = "roster.invalid"

# full_name, email, state, district, language, role, aliases seen in the forms.
ROSTER = (
	# Karnataka — emails from the invoicing sheet.
	("Pratima Shrirang Joshi", "advpratimajoshi@gmail.com", KARNATAKA, "Belagavi", "kn", FELLOW_ROLE,
		("Pratima Joshi",)),
	("Nitin Gangai", "adv.nitingangai@gmail.com", KARNATAKA, "Belagavi", "kn", FELLOW_ROLE, ()),
	("Basawa Prasad Kunale", "basawap@gmail.com", KARNATAKA, "Bengaluru Urban", "kn", FELLOW_ROLE,
		("Basawa Prasad",)),
	("D K Sandarshini", "sandarshini1986@gmail.com", KARNATAKA, "Bengaluru Urban", "kn", FELLOW_ROLE,
		("DK Sandarsini", "D K Sandarsini", "Sandarshini")),
	("Muniraj N", "munirajado444@gmail.com", KARNATAKA, "Chikkaballapur", "kn", FELLOW_ROLE,
		("Muniraja N",)),
	("Pramod H M", "pramodbolt744@gmail.com", KARNATAKA, "Chitradurga", "kn", FELLOW_ROLE,
		("Pramod HM",)),
	("Rudresha K H", "kruper265@gmail.com", KARNATAKA, "Davanagere", "kn", FELLOW_ROLE,
		("Rudresh KH", "Rudresh K H")),
	("Satisha C", "aravindjanashakti@gmail.com", KARNATAKA, "Davanagere", "kn", FELLOW_ROLE,
		("Sathish C", "Satish C")),
	("Sireen Bani", "shireenbani121@gmail.com", KARNATAKA, "Dharwad", "kn", FELLOW_ROLE, ()),
	("Priya P V", "priyapaika10@gmail.com", KARNATAKA, "Dakshina Kannada", "kn", FELLOW_ROLE,
		("PriyaPV",)),
	("Krishna Prasad N R", "adv.kpnadsar@gmail.com", KARNATAKA, "Dakshina Kannada", "kn", FELLOW_ROLE,
		("Krishna Prasad",)),
	("D C Manjesha", "manjeshmavinakere5@gmail.com", KARNATAKA, "Hassan", "kn", FELLOW_ROLE,
		("DC Manjesha", "DC Manjesha ( Manjesh Mavinakere)", "Manjesh Mavinakere")),
	("Manohar Bettjewargi", "manoharbettjewargi@gmail.com", KARNATAKA, "Kalaburagi", "kn", FELLOW_ROLE,
		("Manohar Betjiewargi",)),
	("Shubha R Goankar", "shubha.rgaonkar@gmail.com", KARNATAKA, "Uttara Kannada", "kn", FELLOW_ROLE,
		("Shubha Goankar",)),
	("Mabuhussain Gudihindalara", "husenhusen1435@gmail.com", KARNATAKA, "Koppal", "kn", FELLOW_ROLE,
		("Mabuhussain G",)),
	("Vijayalaxmi Hosamani", "vijaya.mh21@gmail.com", KARNATAKA, "Raichur", "kn", FELLOW_ROLE,
		("Vijayalaxmi H",)),

	# Bihar — roster sheet only: no email, no mobile, no enrolment number yet.
	("Abhishek Kumar", None, BIHAR, "Patna", "hi", FELLOW_ROLE, ()),
	("Anand Ranjana", None, BIHAR, "Buxar", "hi", FELLOW_ROLE, ()),
	("Cynthia Mathews", None, BIHAR, "Bhojpur", "hi", FELLOW_ROLE, ()),
	("Dharam Kishore", None, BIHAR, "Nalanda", "hi", FELLOW_ROLE, ()),
	("Kumari Adity", None, BIHAR, "Gaya", "hi", FELLOW_ROLE, ()),
	("Mukesh Paswan", None, BIHAR, "Muzaffarpur", "hi", FELLOW_ROLE, ()),
	("Prashant Kumar", None, BIHAR, "Jehanabad", "hi", FELLOW_ROLE, ()),
	("Preety Choudhary", None, BIHAR, "Patna", "hi", FELLOW_ROLE, ()),
	("Shubham Shivansh", None, BIHAR, "East Champaran", "hi", FELLOW_ROLE, ()),
	("Sunita Kumari", None, BIHAR, "Saran", "hi", FELLOW_ROLE, ()),

	# The people the roster sheet names as who each cohort reports to. Karnataka's
	# manager also runs awareness sessions of her own, which is why she appears in
	# the Legal Awareness form.
	("Shirisha B Reddy", None, KARNATAKA, "Bengaluru Urban", "en", MANAGER_ROLE,
		("Shirisha Reddy", "Shirisha B. Reddy")),
	("Sakshi Bhatnagar", None, BIHAR, "Patna", "en", MANAGER_ROLE, ()),
	("Akanksha Shahi", None, BIHAR, "Patna", "en", MANAGER_ROLE, ()),
	# Runs sessions alongside the Karnataka manager; role confirmed as coordinator
	# with Nyaaya before this is treated as final.
	("Gagana M", None, KARNATAKA, "Bengaluru Urban", "kn", COORDINATOR_ROLE, ()),
)

# Karnataka fellows report to the state manager; Bihar's two managers share the
# cohort, so `assigned_coordinator` is left for Nyaaya to set per fellow.
STATE_MANAGER = {KARNATAKA: "Shirisha B Reddy"}


def email_for(full_name, email):
	if email:
		return email
	slug = "".join(ch.lower() if ch.isalnum() else "." for ch in full_name).strip(".")
	while ".." in slug:
		slug = slug.replace("..", ".")
	return f"{slug}@{PLACEHOLDER_DOMAIN}"


def by_alias():
	"""Every spelling of a name → the roster entry it belongs to, lowercased."""
	index = {}
	for entry in ROSTER:
		full_name, aliases = entry[0], entry[6]
		for name in (full_name, *aliases):
			index[name.strip().lower()] = entry
	return index
