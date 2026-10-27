frappe.ui.form.on("New Client Onboarding", {
	// A fellow onboards their own clients and nobody else's; managers do it for anyone.
	// This only hides the choice — permissions.py refuses the write either way.
	refresh(frm) {
		const roles = frappe.user_roles;
		const fellow_only =
			roles.includes("Samvidhaan Fellow") &&
			!roles.includes("State Manager") &&
			!roles.includes("System Manager");
		frm.set_df_property("fellow", "read_only", fellow_only ? 1 : 0);
	},
});
