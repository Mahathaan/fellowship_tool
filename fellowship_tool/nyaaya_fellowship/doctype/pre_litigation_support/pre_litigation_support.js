// State Managers and Coordinators approve or reject a fellow's request from here.
// The server refuses the change to anyone else; these buttons only make it one click.
frappe.ui.form.on("Pre Litigation Support", {
	refresh(frm) {
		const can = ["State Manager", "Coordinator", "Central Team IT", "System Manager"].some((r) => frappe.user.has_role(r));
		if (frm.is_new() || !can || frm.doc.approval_status !== "Pending") return;
		const decide = (status) => {
			frm.set_value("approval_status", status);
			frm.save();
		};
		frm.add_custom_button(__("Approve"), () => decide("Approved")).addClass("btn-primary");
		frm.add_custom_button(__("Reject"), () =>
			frappe.confirm(__("Reject this request? The fellow will see it as not approved."), () => decide("Rejected"))
		);
	},
});
