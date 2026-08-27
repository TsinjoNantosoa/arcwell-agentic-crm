from prometheus_client import REGISTRY, Counter, Histogram

HTTP_REQUESTS = Counter("http_requests_total", "HTTP requests", ["method", "path", "status"])
HTTP_ERRORS = Counter("http_errors_total", "HTTP error responses", ["method", "path", "status"])
HTTP_DURATION = Histogram("http_request_duration_seconds", "HTTP request duration", ["method", "path"])
AI_REQUESTS = Counter("ai_requests_total", "AI requests", ["feature", "provider", "status"])
AI_DURATION = Histogram("ai_request_duration_seconds", "AI request duration", ["feature", "provider"])
AI_TOKENS = Counter("ai_tokens_total", "AI tokens", ["direction"])
TOOL_CALLS = Counter("tool_calls_total", "Controlled tool calls", ["tool", "decision"])
AUTOMATION_RUNS = Counter("automation_runs_total", "Automation runs", ["status"])
BACKGROUND_JOBS = Counter("background_jobs_total", "Background jobs", ["job", "status"])


def prometheus_sample_total(metric_name: str) -> float:
    return sum(float(sample.value) for metric in REGISTRY.collect() for sample in metric.samples if sample.name == metric_name)
