"""The journey 001 -> 009 in the browser, on the integrated site. The two accepted browser drivers run unchanged; only the site differs.

Restore `opening` and start serve-isolated.py first. Usage, each with --output DIRECTORY:
  journey.py plan-to-production [--from STAGE] [--until STAGE]   forecast, plan, proposal, release, purchase, production, follow-up
  journey.py cost [--walk]                                       Feature 009; needs the phases baselines, batch and language
"""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
SPECS = HERE.parents[1]
RUNTIME = Path("/workspace/development/lmd-bench/verification/int009-runtime-20261221")
SITE, BASE = "led-int009-demo.localhost", "http://127.0.0.1:18510"


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, SPECS / path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def module(*words):
    answer = subprocess.run([sys.executable, "-W", "ignore", "-B", "-m", "led_planning.tests.integrated_009_site", *words], capture_output=True, text=True)
    assert answer.returncode == 0, f"{words}: {answer.stdout[-600:]} {answer.stderr[-600:]}"
    return answer.stdout


def phase(name):
    assert '"failed": 0' in module(name), name


def native_step(name):
    return json.loads(module("step", name).strip().splitlines()[-1])


def production():
    driver = load("integrated_browser", "integration-006-008/browser/integrated-journey.py")
    driver.replay.RUNTIME = driver.replay.f005.RUNTIME = RUNTIME
    driver.replay.f005.base.BASE = BASE
    driver.replay.native_step = native_step
    driver.DEMO, driver.phase = RUNTIME / "demo.json", phase
    step = driver.Journey.step
    # The accepted label holds the quantity of 2026-12-20; the plan of another day needs another quantity.
    driver.Journey.step = lambda self, name, *args, **facts: step(self, name.replace("of 776", f"of {self.d['need']}"), *args, **facts)
    return driver.main, "integrated-browser-journey.json"


def cost():
    driver = load("cost_browser", "009-production-cost-explanation/browser/browser-replay.py")
    driver.RUNTIME = driver.f006.RUNTIME = driver.f006.f005.RUNTIME = RUNTIME
    driver.f006.f005.base.BASE = BASE
    return driver.main, "demo-walkthrough.json" if "--walk" in sys.argv else "browser-journey.json"


def main():
    part = sys.argv.pop(1)
    run, report = {"plan-to-production": production, "cost": cost}[part]()
    output = Path(sys.argv[sys.argv.index("--output") + 1]).resolve()
    try:
        run()
    finally:
        path = output / report
        if path.exists():  # The accepted drivers write the name of their own site.
            path.write_text(json.dumps({**json.loads(path.read_text()), "site": SITE}, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
