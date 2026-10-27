frappe.ui.form.on("Client Counselling", {
	// A fellow logs their own counselling and nobody else's; managers log for anyone.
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
