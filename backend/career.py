"""Role-specific emphasis with a conservative fallback to course evidence."""
import re

ROLE_FOCUS = (
    (r"network|cloud admin", "GCP Networking", "Explain and sketch how traffic reaches a private service."),
    (r"storage|backup|recovery|resilien", "Storage and Recovery", "Explain how to restore a deleted object and verify recovery."),
    (r"reliability|architect|recovery|resilien", "Resilience and Recovery", "Compare design choices against recovery time and data-loss goals."),
    (r"devops|release|platform|sre", "Delivery Pipelines", "Walk through release gates, metrics, and a rollback decision."),
    (r"kubernetes|platform|sre", "Kubernetes and Containers", "Explain how a workload rolls out and how probes affect traffic."),
    (r"iam|security|governance|admin", "Identity and Governance", "Defend a least-privilege access design during an interview."),
    (r"operations|sre|cloud admin", "Identity and Operations", "Describe the logs, alerts, and identities needed for an operational handoff."),
    (r"ml engineer|ai engineer|llm|generative", "Generative AI", "Explain retrieval, evidence checks, and how you would test an assistant."),
    (r"eval|responsible ai|safety|ml engineer|ai engineer", "Evaluation and Safety", "Describe how you would catch a quality regression before release."),
    (r"data scien|analyst|ml engineer", "Model Evaluation", "Explain your metric choice and how you would detect leakage."),
    (r"data scien|analyst|data engine", "Data Preparation", "Explain why preprocessing must be fitted on training data only."),
    (r"soc|security|incident", "Identity and Monitoring", "Describe the evidence and criteria you would use to triage an alert."),
);


def focus_for(role, topics):
    return {topic:action for pattern,topic,action in ROLE_FOCUS
            if topic in topics and re.search(pattern,role.casefold())}

