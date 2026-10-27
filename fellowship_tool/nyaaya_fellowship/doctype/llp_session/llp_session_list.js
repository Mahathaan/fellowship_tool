frappe.listview_settings["LLP Session"] = {
	add_fields: ["status"],
	get_indicator(doc) {
		const colour = { Planned: "orange", Conducted: "blue", Reported: "green" }[doc.status];
		return [__(doc.status), colour || "gray", "status,=," + doc.status];
	},
};
