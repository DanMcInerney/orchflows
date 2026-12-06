"""Run the unit suite in parallel across worker processes.

The canonical fast invocation is `python -B scripts/run_tests.py`; the serial
`python -m unittest discover -s tests` stays valid and runs the same tests. Each unit of work is one
top-level test module, one example-library test file, or one class of a long file, so expensive modules
overlap instead of queueing. Workers are a persistent `multiprocessing` pool: process creation on Windows
is the suite's scarcest resource, so units reuse workers rather than paying for a fresh interpreter each.
Units that launch many subprocesses or assert real-time behaviour (caps, overlap, preflight selfchecks)
are admitted a few at a time, because saturating the machine's process-creation queue makes those
assertions fail; in-process units fill the remaining workers freely. On Windows the defaults cap the pool at
four workers and serialize subprocess-heavy units. Totals are checked against the
serial loader's count, so a unit that silently loads nothing fails the run.
"""
from __future__ import annotations

import argparse
import importlib.util
import io
import multiprocessing
import os
import sys
import time
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TESTS = ROOT / "tests"
LIBRARY_LOADER = "test_example_library_tests"
# Long files run one class per unit, so their independent classes overlap across workers.
SPLIT_FILES = {"test_meta_selfvalidation.py", "test_benchkit_runs.py", "test_benchkit_cli.py", "test_meta_conform.py"}
# Rough seconds per unit from profiling; unlisted units default small. Longest units start first.
EXPECTED = {
    "test_meta_selfvalidation.py::QuickSelfcheckTests": 130.0,
    "test_benchkit_runs.py::StatusTests": 14.0, "test_benchkit_runs.py::ResumeTests": 9.0,
    "test_benchkit_runs.py::CapTests": 9.0, "test_benchkit_runs.py::InterruptTests": 4.0,
    "test_benchkit_cli.py::PreflightTests": 8.0, "test_benchkit_cli.py::RescoreAndCompareTests": 9.0,
    "test_benchkit_cli.py::GradeTests": 6.0, "test_meta_conform.py::RunTests": 17.0,
    "test_meta_crosscheck.py": 16.0, "test_home_setup": 15.0, "test_meta_isolation.py": 15.0,
    "test_home_cli": 13.0, "test_e2e_framework": 12.0, "test_meta_members.py": 10.0,
    "test_calendar_random.py": 9.0, "test_upgrade_e2e": 9.0, "test_meta_confirm.py": 9.0,
    "test_benchkit_schedule.py": 7.0, "test_e2e_journeys": 7.0, "test_e2e_launch": 7.0,
    "test_benchkit_selfcheck.py": 7.0, "test_benchkit_boundary.py": 6.0,
    "test_calendar_reference_floor.py": 5.0, "test_next_stage_plain_cases": 5.0,
    "test_benchkit_launch.py": 5.0, "test_domain_logtriage.py": 4.0, "test_domain_scheduling.py": 4.0,
    "test_calendar_agent.py": 4.0, "test_e2e_case_checks": 4.0, "test_gate_study": 4.0,
    "test_meta_pool.py": 4.0, "test_next_stage_authoring_cases": 3.0, "test_meta_selfvalidation.py::OperatorTests": 8.0,
}
# Units that launch subprocess storms or assert wall-clock margins; at most --spawny of these run at once.
SPAWNY = {
    "test_home_setup", "test_home_cli", "test_upgrade_e2e",
    "test_e2e_framework", "test_e2e_journeys", "test_e2e_launch",
    "test_benchkit_adapters.py", "test_benchkit_boundary.py", "test_benchkit_cli.py",
    "test_benchkit_identity.py", "test_benchkit_launch.py", "test_benchkit_runs.py",
    "test_benchkit_schedule.py", "test_benchkit_selfcheck.py",
    "test_meta_confirm.py", "test_meta_conform.py", "test_meta_crosscheck.py", "test_meta_execute.py",
    "test_meta_isolation.py", "test_meta_members.py", "test_meta_pool.py", "test_meta_selfvalidation.py",
    "test_domain_logtriage.py", "test_calendar_agent.py",
}
# Units whose assertions ride on real-time margins: the kit's preflight selfcheck, scheduler overlap, caps
# around sleeping fixtures, or orphan-reaping windows. They run first, a few at a time, beside in-process
# units only, because sharing the process-creation queue with the big storms fails those margins.
MARGIN = {"test_meta_conform.py", "test_meta_execute.py", "test_meta_members.py", "test_benchkit_selfcheck.py",
          "test_benchkit_cli.py", "test_benchkit_runs.py", "test_benchkit_schedule.py", "test_benchkit_launch.py",
          "test_benchkit_adapters.py", "test_benchkit_identity.py", "test_domain_logtriage.py",
          "test_calendar_agent.py", "test_e2e_framework", "test_e2e_journeys", "test_e2e_launch"}
MARGIN_JOBS = 2


def _is_margin(unit: dict) -> bool:
    return unit["id"] in MARGIN or unit["id"].split("::")[0] in MARGIN


def _is_spawny(unit: dict) -> bool:
    return unit["id"].split("::")[0] in SPAWNY


def _loader_module():
    if str(TESTS) not in sys.path:
        sys.path.insert(0, str(TESTS))
    return __import__(LIBRARY_LOADER)


def _load_library_module(path: Path):
    """Import one example-library test file exactly as the serial loader does."""
    telt = _loader_module()
    name = telt.module_name(path)
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    try:
        spec.loader.exec_module(module)
    except Exception:
        del sys.modules[name]
        raise
    return module


def _classes_of(path: Path) -> list[str]:
    module = _load_library_module(path)
    return sorted(name for name, value in vars(module).items()
                  if isinstance(value, type) and issubclass(value, unittest.TestCase)
                  and value.__module__ == module.__name__
                  and unittest.TestLoader().getTestCaseNames(value))


def units() -> list[dict]:
    """Every unit of the suite, longest expected first."""
    out = []
    for path in sorted(TESTS.glob("test_*.py")):
        if path.stem != LIBRARY_LOADER:
            out.append({"id": path.stem, "kind": "module", "name": path.stem})
    out.append({"id": LIBRARY_LOADER, "kind": "library-check"})
    telt = _loader_module()
    for path in telt.library_test_files():
        if path.name in SPLIT_FILES:
            for name in _classes_of(path):
                out.append({"id": f"{path.name}::{name}", "kind": "library", "path": str(path), "class": name})
        else:
            out.append({"id": path.name, "kind": "library", "path": str(path)})
    return sorted(out, key=lambda unit: -EXPECTED.get(unit["id"], 1.0))


def _suite_for(unit: dict) -> unittest.TestSuite:
    loader = unittest.TestLoader()
    if unit["kind"] == "module":
        if str(TESTS) not in sys.path:
            sys.path.insert(0, str(TESTS))
        return loader.loadTestsFromName(unit["name"])
    if unit["kind"] == "library-check":
        telt = _loader_module()
        telt.load_tests(loader, unittest.TestSuite(), None)   # imports every library file into LOADED
        return loader.loadTestsFromTestCase(telt.ExampleLibraryTests)
    module = _load_library_module(Path(unit["path"]))
    if unit.get("class"):
        return loader.loadTestsFromTestCase(getattr(module, unit["class"]))
    return loader.loadTestsFromModule(module)


def _flat(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from _flat(item)
        else:
            yield item


def run_unit(unit: dict) -> dict:
    began = time.perf_counter()
    quiet = io.StringIO()
    try:
        with redirect_stdout(quiet), redirect_stderr(quiet):
            suite = _suite_for(unit)
            result = unittest.TextTestRunner(stream=quiet, verbosity=0).run(suite)
        problems = [f"{kind}: {test}\n{text}" for kind, outcomes in
                    (("FAIL", result.failures), ("ERROR", result.errors)) for test, text in outcomes]
        return {"id": unit["id"], "tests": result.testsRun, "skipped": len(result.skipped),
                "problems": problems, "seconds": time.perf_counter() - began}
    except Exception as error:  # noqa: BLE001 - a unit that cannot load is a failure of the run
        return {"id": unit["id"], "tests": 0, "skipped": 0, "seconds": time.perf_counter() - began,
                "problems": [f"ERROR: unit {unit['id']} could not run: {type(error).__name__}: {error}"]}


def serial_count() -> int:
    """What `unittest discover -s tests` would run, for the totals check."""
    suite = unittest.TestLoader().discover(str(TESTS), pattern="test_*.py")
    return suite.countTestCases()


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    windows = os.name == "nt"
    parser.add_argument("--jobs", type=int, default=min(4 if windows else 12, os.cpu_count() or 4),
                        help="worker processes (default: %(default)s)")
    parser.add_argument("--spawny", type=int, default=1 if windows else 4,
                        help="subprocess-heavy or timing-sensitive units at once (default: %(default)s)")
    arguments = parser.parse_args(argv)
    if arguments.jobs < 1 or arguments.spawny < 1:
        parser.error("--jobs and --spawny must both be at least 1")
    margin_limit = min(MARGIN_JOBS, arguments.spawny)
    began = time.perf_counter()
    work = units()
    expected = serial_count()
    spawny = [unit for unit in work if _is_spawny(unit) and not _is_margin(unit)]
    margin = [unit for unit in work if _is_margin(unit)]
    light = [unit for unit in work if not _is_spawny(unit) and not _is_margin(unit)]
    results = []
    with multiprocessing.Pool(processes=arguments.jobs) as pool:
        running = []   # (unit, AsyncResult)
        while margin or spawny or light or running:
            done = [(unit, task) for unit, task in running if task.ready()]
            running = [(unit, task) for unit, task in running if not task.ready()]
            results += [task.get() for _, task in done]
            margin_running = sum(1 for unit, _ in running if _is_margin(unit))
            spawny_running = sum(1 for unit, _ in running if _is_spawny(unit) and not _is_margin(unit))
            while margin and margin_running < margin_limit and len(running) < arguments.jobs:
                unit = margin.pop(0)
                running.append((unit, pool.apply_async(run_unit, (unit,))))
                margin_running += 1
            while (not margin and not margin_running) and spawny and spawny_running < arguments.spawny \
                    and len(running) < arguments.jobs:
                unit = spawny.pop(0)
                running.append((unit, pool.apply_async(run_unit, (unit,))))
                spawny_running += 1
            while light and len(running) < arguments.jobs:
                unit = light.pop(0)
                running.append((unit, pool.apply_async(run_unit, (unit,))))
            time.sleep(0.05)
    total = sum(result["tests"] for result in results)
    skipped = sum(result["skipped"] for result in results)
    problems = [problem for result in results for problem in result["problems"]]
    for result in sorted(results, key=lambda r: -r["seconds"])[:10]:
        print(f"{result['seconds']:8.1f}s  {result['tests']:4d} tests  {result['id']}")
    for problem in problems:
        print("\n" + problem)
    if total != expected:
        problems.append(f"count mismatch: ran {total} tests, serial discovery loads {expected}")
        print(f"\ncount mismatch: ran {total} tests, serial discovery loads {expected}")
    wall = time.perf_counter() - began
    verdict = "OK" if not problems else "FAILED"
    print(f"\n{verdict}: {total} tests ({skipped} skipped), {len(problems)} problem(s), "
          f"{wall:.1f}s wall on {arguments.jobs} workers ({arguments.spawny} spawny)")
    return 0 if not problems else 1


if __name__ == "__main__":
    raise SystemExit(main())
