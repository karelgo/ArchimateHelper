"""The sample project used by the end-to-end and golden-file tests.

It is expressed as a list of (question_id, value) answers rather than a
hand-built model, so it exercises the real interview engine on the way in.
"""

ANSWERS = [
    ("project_name", "Claims platform renewal"),
    (
        "project_purpose",
        "Replace the mainframe claims engine with a supported platform before vendor support ends.",
    ),
    (
        "project_decision",
        "Whether to buy a claims package or extend the existing case management system.",
    ),
    ("project_audience", ["executive sponsor", "business owner", "solution architect", "security officer"]),
    ("project_scope_in", "Claims intake, assessment and payment for private lines."),
    ("project_scope_out", "Commercial lines, fraud investigation tooling, the customer portal."),
    ("project_horizon", "next (6-18 months)"),
    (
        "layers_in_scope",
        ["motivation", "strategy", "business", "application", "technology", "implementation"],
    ),
    (
        "project_assumptions",
        [
            {
                "name": "Mainframe support genuinely ends in December next year",
                "owner": "Vendor account manager",
                "description": "Confirm in writing at the next quarterly review.",
            },
            {
                "name": "Claims volume stays within 10 percent of today",
                "owner": "Head of claims",
                "description": "Check against the annual plan before the design is frozen.",
            },
        ],
    ),
    # -- motivation --------------------------------------------------------
    (
        "mot_stakeholders",
        [
            {"name": "Head of claims", "description": "Owns the claims operation.", "owner": "M. Vermeer"},
            {"name": "Chief information officer", "description": "Owns the platform estate.", "owner": ""},
            {"name": "Data protection officer", "description": "Owns lawful handling of claimant data.", "owner": ""},
        ],
    ),
    (
        "mot_drivers",
        [
            {"name": "Mainframe support ends", "description": "The vendor withdraws support next year.", "criticality": "high"},
            {"name": "Claims handling is too slow", "description": "Average settlement takes eleven days.", "criticality": "medium"},
        ],
    ),
    (
        "mot_assessments",
        [
            {"name": "No in-house mainframe skills remain", "description": "Two of three specialists retire this year."},
            {"name": "Manual re-keying causes most delay", "description": "Measured across 400 sampled claims."},
        ],
    ),
    (
        "mot_goals",
        [
            {"name": "Settle claims within three days", "description": "Median, measured monthly.", "owner": "Head of claims"},
            {"name": "Run on supported technology", "description": "No component past its support date.", "owner": "CIO"},
        ],
    ),
    (
        "mot_outcomes",
        [
            {"name": "Median settlement time of three days", "description": "Reported in the monthly operations pack.", "owner": "Head of claims"},
            {"name": "Zero unsupported components in production", "description": "Checked at each release.", "owner": "CIO"},
        ],
    ),
    (
        "mot_principles",
        [
            {"name": "Buy before build", "description": "Only build what is genuinely specific to us.", "owner": "Architecture board"},
            {"name": "Claimant data stays inside the EU", "description": "Applies to storage, processing and backups.", "owner": "DPO"},
        ],
    ),
    (
        "mot_requirements",
        [
            {"name": "Automatic intake of digital claim forms", "description": "No re-keying from the portal.", "owner": "Head of claims", "criticality": "high"},
            {"name": "Audit trail for every assessment decision", "description": "Retained for seven years.", "owner": "DPO", "criticality": "high"},
            {"name": "Straight-through processing for simple claims", "description": "Under a defined value threshold.", "owner": "Head of claims", "criticality": "medium"},
        ],
    ),
    (
        "mot_constraints",
        [
            {"name": "Delivery before December next year", "description": "The support end date is fixed.", "owner": "Programme board"},
            {"name": "No increase in run cost", "description": "The operating budget is flat.", "owner": "CFO"},
        ],
    ),
    # -- strategy ----------------------------------------------------------
    (
        "str_capabilities",
        [
            {"name": "Claims assessment", "description": "Deciding what is payable.", "owner": "Head of claims", "criticality": "high"},
            {"name": "Payment execution", "description": "Getting money to the claimant.", "owner": "Finance", "criticality": "high"},
            {"name": "Fraud screening", "description": "Spotting claims that need a closer look.", "owner": "Risk", "criticality": "medium"},
        ],
    ),
    (
        "str_resources",
        [
            {"name": "Claims assessor team", "description": "Twenty-eight assessors across two sites.", "owner": "Head of claims", "cost_build": "n/a", "cost_run": "approx 2.1m per year"},
        ],
    ),
    (
        "str_value_streams",
        [
            {"name": "Report a claim", "description": "Claimant tells us something happened.", "owner": "Head of claims"},
            {"name": "Assess the claim", "description": "We decide what is payable.", "owner": "Head of claims"},
            {"name": "Settle the claim", "description": "We pay and close.", "owner": "Finance"},
        ],
    ),
    (
        "str_courses",
        [
            {"name": "Buy a claims package", "description": "Configure a market product."},
            {"name": "Extend case management", "description": "Build claims handling onto what we already run."},
        ],
    ),
    # -- business ----------------------------------------------------------
    (
        "bus_actors",
        [
            {"name": "Claims department", "description": "Handles all private lines claims.", "owner": "Head of claims"},
            {"name": "Finance department", "description": "Executes payments.", "owner": "CFO"},
        ],
    ),
    (
        "bus_roles",
        [
            {"name": "Claims assessor", "description": "Decides whether and what to pay."},
            {"name": "Payments officer", "description": "Releases approved payments."},
        ],
    ),
    (
        "bus_processes",
        [
            {"name": "Register claim", "description": "Capture the claim and check it is complete.", "owner": "Claims department", "status": "changed", "criticality": "high"},
            {"name": "Assess claim", "description": "Decide liability and amount.", "owner": "Claims department", "status": "changed", "criticality": "high"},
            {"name": "Pay claim", "description": "Release the payment and close the claim.", "owner": "Finance department", "status": "as-is", "criticality": "high"},
        ],
    ),
    (
        "bus_services",
        [
            {"name": "Claims handling", "description": "What a policyholder experiences when they claim.", "owner": "Head of claims", "criticality": "high"},
        ],
    ),
    (
        "bus_objects",
        [
            {"name": "Claim", "description": "One reported loss and everything about it.", "owner": "Head of claims", "criticality": "high"},
            {"name": "Policy", "description": "The contract the claim is made against.", "owner": "Underwriting", "criticality": "high"},
        ],
    ),
    (
        "bus_products",
        [
            {"name": "Home insurance", "description": "Buildings and contents cover.", "owner": "Product management"},
        ],
    ),
    # -- application -------------------------------------------------------
    (
        "app_components",
        [
            {"name": "Mainframe claims engine", "description": "The system being replaced.", "status": "removed", "owner": "IT operations", "criticality": "high", "cost_build": "n/a", "cost_run": "1.4m per year"},
            {"name": "Claims platform", "description": "The replacement.", "status": "new", "owner": "Claims IT", "criticality": "high", "cost_build": "3.2m one-off", "cost_run": "0.9m per year"},
            {"name": "Payment hub", "description": "Existing shared payment service.", "status": "as-is", "owner": "Finance IT", "criticality": "high", "cost_build": "", "cost_run": "0.3m per year"},
        ],
    ),
    (
        "app_services",
        [
            {"name": "Claim registration service", "description": "Accepts a new claim.", "status": "new", "owner": "Claims IT"},
            {"name": "Assessment support service", "description": "Scores and routes a claim.", "status": "new", "owner": "Claims IT"},
            {"name": "Payment execution service", "description": "Sends a payment instruction.", "status": "as-is", "owner": "Finance IT"},
        ],
    ),
    (
        "app_interfaces",
        [
            {"name": "Claims REST API", "description": "Used by the portal and by internal tools.", "status": "new"},
        ],
    ),
    (
        "app_data_objects",
        [
            {"name": "Claim record", "description": "The stored claim and its history.", "status": "new", "owner": "Claims IT", "criticality": "high"},
            {"name": "Payment instruction", "description": "What is sent to the bank.", "status": "as-is", "owner": "Finance IT", "criticality": "high"},
        ],
    ),
    # -- technology --------------------------------------------------------
    (
        "tech_nodes",
        [
            {"name": "EU container platform", "description": "Managed Kubernetes in the Amsterdam region.", "status": "new", "owner": "Platform team", "cost_run": "0.4m per year"},
            {"name": "Mainframe", "description": "The system being decommissioned.", "status": "removed", "owner": "IT operations", "cost_run": "0.8m per year"},
        ],
    ),
    (
        "tech_system_software",
        [
            {"name": "PostgreSQL 16", "description": "Claims database.", "status": "new", "owner": "Platform team"},
        ],
    ),
    (
        "tech_services",
        [
            {"name": "Managed database service", "description": "Backed-up, EU-hosted database.", "status": "new", "owner": "Platform team"},
        ],
    ),
    (
        "tech_artifacts",
        [
            {"name": "Claims platform container image", "description": "Built by the delivery pipeline.", "status": "new"},
        ],
    ),
    (
        "tech_networks",
        [
            {"name": "Internal service network", "description": "Private network between platform services.", "status": "as-is"},
        ],
    ),
    # -- implementation ----------------------------------------------------
    (
        "impl_work_packages",
        [
            {"name": "Build the claims platform", "description": "Configure and integrate the new platform.", "owner": "Claims IT", "cost_build": "3.2m"},
            {"name": "Migrate claims data", "description": "Move open and closed claims across.", "owner": "Data team", "cost_build": "0.4m"},
            {"name": "Decommission the mainframe", "description": "Switch off and archive.", "owner": "IT operations", "cost_build": "0.2m"},
        ],
    ),
    (
        "impl_deliverables",
        [
            {"name": "Claims platform in production", "description": "Live and handling new claims.", "owner": "Claims IT"},
            {"name": "Migrated claims history", "description": "Seven years of claims available.", "owner": "Data team"},
        ],
    ),
    (
        "impl_plateaus",
        [
            {"name": "Today", "description": "Everything runs on the mainframe.", "owner": ""},
            {"name": "Parallel running", "description": "New claims on the platform, history on the mainframe.", "owner": ""},
            {"name": "Target", "description": "Everything on the platform, mainframe gone.", "owner": ""},
        ],
    ),
    (
        "impl_gaps",
        [
            {"name": "No automated intake today", "description": "All claims are re-keyed by hand.", "criticality": "high"},
        ],
    ),
]


# Relationship grid answers are expressed by element name so this file does not
# have to know the generated ids. The test resolves them.
RELATIONSHIPS = [
    ("rel_actor_performs_process", [("Claims department", "Register claim"), ("Claims department", "Assess claim"), ("Finance department", "Pay claim")]),
    ("rel_process_sequence", [("Register claim", "Assess claim"), ("Assess claim", "Pay claim")]),
    ("rel_service_serves_process", [("Claims handling", "Register claim")]),
    ("rel_product_bundles", [("Home insurance", "Claims handling")]),
    ("rel_app_supports_process", [("Claims platform", "Register claim"), ("Claims platform", "Assess claim"), ("Payment hub", "Pay claim"), ("Mainframe claims engine", "Assess claim")]),
    ("rel_app_to_app", [("Claims platform", "Payment hub")]),
    ("rel_app_accesses_data", [("Claims platform", "Claim record", "readwrite"), ("Payment hub", "Payment instruction", "write")]),
    ("rel_node_hosts_app", [("EU container platform", "Claims platform"), ("Mainframe", "Mainframe claims engine")]),
    ("rel_node_contains", [("EU container platform", "PostgreSQL 16")]),
    ("rel_tech_serves_app", [("Managed database service", "Claims platform")]),
    (
        "rel_capability_realized",
        [
            ("Claims platform", "Claims assessment"),
            ("Payment hub", "Payment execution"),
            ("Assess claim", "Claims assessment"),
            ("Claims assessor team", "Claims assessment"),
        ],
    ),
    ("rel_value_stream_sequence", [("Report a claim", "Assess the claim"), ("Assess the claim", "Settle the claim")]),
    ("rel_requirement_realizes", [("Automatic intake of digital claim forms", "Settle claims within three days"), ("Audit trail for every assessment decision", "Claimant data stays inside the EU"), ("Straight-through processing for simple claims", "Settle claims within three days")]),
    ("rel_driver_from_stakeholder", [("Head of claims", "Claims handling is too slow"), ("Chief information officer", "Mainframe support ends"), ("Data protection officer", "Claimant data stays inside the EU")]),
    ("rel_assessment_influences", [("No in-house mainframe skills remain", "Mainframe support ends"), ("Manual re-keying causes most delay", "Claims handling is too slow")]),
    ("rel_realizes_goal", [("Claims platform", "Automatic intake of digital claim forms"), ("Claims platform", "Run on supported technology"), ("EU container platform", "Claimant data stays inside the EU")]),
    ("rel_workpackage_delivers", [("Build the claims platform", "Claims platform in production"), ("Migrate claims data", "Migrated claims history")]),
    ("rel_deliverable_reaches_plateau", [("Claims platform in production", "Parallel running"), ("Migrated claims history", "Target")]),
    ("rel_plateau_sequence", [("Today", "Parallel running"), ("Parallel running", "Target")]),
    ("rel_object_structure", [("Claim record", "Claim"), ("Payment instruction", "Claim")]),
]


def apply_to(model, questionnaire, config):
    """Run every answer through the real engine. Returns the model."""
    from app.interview import engine

    for question_id, value in ANSWERS:
        engine.apply_answer(model, questionnaire, question_id, value, config)

    by_name = {}
    for element in model.elements:
        by_name.setdefault(element.name, element.id)

    for question_id, pairs in RELATIONSHIPS:
        payload = []
        for pair in pairs:
            source_name, target_name = pair[0], pair[1]
            if source_name not in by_name or target_name not in by_name:
                raise AssertionError(
                    "sample project names an element that does not exist: %r or %r"
                    % (source_name, target_name)
                )
            entry = {"source": by_name[source_name], "target": by_name[target_name]}
            if len(pair) > 2:
                entry["access_mode"] = pair[2]
            payload.append(entry)
        engine.apply_answer(model, questionnaire, question_id, payload, config)

    return model
