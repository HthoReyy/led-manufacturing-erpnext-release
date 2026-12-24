"""Validate the completed Feature 004 review packet and protected workspace."""
from pathlib import Path
import hashlib
import json
import re
import subprocess

ROOT = Path(__file__).resolve().parents[3]
FEATURE = ROOT / "specs/004-intelligent-forecast-planning"


def git(path, *args):
    return subprocess.check_output(["git", "-C", str(path), *args])


def main():
    baseline = json.loads((FEATURE / "workspace-baseline.json").read_text())
    results = {}

    def check(name, condition):
        results[name] = bool(condition)
        if not condition:
            raise AssertionError(name)

    for label in ("feature003", "main"):
        expected = baseline[label]
        location = expected["path"]
        check(label + " HEAD", git(location, "rev-parse", "HEAD").decode().strip() == expected["head"])
        check(label + " branch", git(location, "branch", "--show-current").decode().strip() == expected["branch"])
        check(label + " status", git(location, "status", "--porcelain").decode() == expected["status"])
        check(label + " content", hashlib.sha256(git(location, "diff", "--binary", "HEAD")).hexdigest()
              == expected["diff_sha256"])
    for path, expected_hash in baseline["protected_config"].items():
        check("Configuration " + str(Path(path).parent.name),
              hashlib.sha256(Path(path).read_bytes()).hexdigest() == expected_hash)
    check("App mapping", str(Path("/workspace/development/lmd-bench/apps/led_planning").resolve())
          == baseline["app_mapping"])
    check("Parent checkpoint", git(ROOT, "rev-parse", "HEAD").decode().strip() == baseline["feature003"]["head"])
    context = json.loads((ROOT / ".specify/feature.json").read_text())
    check("Feature context", context["feature_directory"] == "specs/004-intelligent-forecast-planning")
    spec = (FEATURE / "spec.md").read_text()
    check("Functional requirements", re.findall(r"\*\*FR-(\d+)\*\*:", spec) == [f"{i:03}" for i in range(1, 17)])
    cases = (FEATURE / "acceptance.md").read_text()
    check("Acceptance cases", len(re.findall(r"^\| AC-\d+", cases, re.M)) == 20)
    tasks = (FEATURE / "tasks.md").read_text()
    check("Completed tasks", re.findall(r"^- \[x\] (T\d+)", tasks, re.M) == [f"T{i:03}" for i in range(1, 34)])
    check("No uncompleted tasks", not re.search(r"^- \[ \] T\d+", tasks, re.M))
    reviewer = (FEATURE / "checklists/design-review.md").read_text()
    check("Reviewer ownership", len(re.findall(r"^- \[ \] CHK", reviewer, re.M)) == 24
          and not re.search(r"^- \[[xX]\] CHK", reviewer, re.M))
    check("Technical authority", "829babbf-91c6-4270-8643-9aa4aaffa8db" in (FEATURE / "technical-review.md").read_text())
    site = json.loads((FEATURE / "integration/site-results.json").read_text())
    check("Live integration", site["counts"] == {"passed": 9, "failed": 0, "skipped": 0})
    browser = json.loads((FEATURE / "integration/browser-material-planning.json").read_text())
    check("Browser downstream", any(row["step"] == "production planner calculates material planning"
                                    for row in browser["journey"]))
    for name in ("forecast-evaluation.png", "generate-forecast.png"):
        check(name, (FEATURE / "integration" / name).read_bytes().startswith(b"\x89PNG"))
    workload = json.loads((FEATURE / "evidence/workload.json").read_text())
    check("Workload cases", len(workload["generation"]) == 40 and len(workload["evaluation"]) == 16)
    check("Workload samples", all(len(case["samples"]) == 3 for group in ("generation", "evaluation")
                                  for case in workload[group]))
    check("No workload errors", all("result" in sample for group in ("generation", "evaluation")
                                   for case in workload[group] for sample in case["samples"]))
    check("No hooks", not (ROOT / ".specify/extensions.yml").exists())
    output = {"checks": results, "passed": len(results), "failed": 0}
    (FEATURE / "evidence/completion-validation.json").write_text(json.dumps(output, indent=2) + "\n")
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
