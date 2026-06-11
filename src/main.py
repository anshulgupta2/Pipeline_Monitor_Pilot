"""CLI entrypoint for Snowflake Agentic Monitor."""

from __future__ import annotations

import argparse

from src.orchestrator.event_loop import MonitoringEventLoop
from src.orchestrator.pipeline_monitor import PipelineMonitor
from src.orchestrator.scheduled_dq_runner import ScheduledDQRunner
from src.tools.run_task_dq import print_dq_result, run_task_dq
from src.tools.task_status_check import check_pipeline_task, print_task_status_report
from src.utils.logger import get_logger

logger = get_logger("main")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Snowflake Agentic Task Monitoring Framework")
    parser.add_argument("--once", action="store_true", help="Run one polling cycle and exit")
    parser.add_argument(
        "--scheduled",
        action="store_true",
        help="Run pipeline monitor (ordered tasks with DQ gating)",
    )
    parser.add_argument(
        "--pipeline",
        default=None,
        help="Run a specific pipeline key from task_policy.yaml (default: all enabled pipelines)",
    )
    parser.add_argument(
        "--job",
        default="LYNKUET_LAAD_DQ",
        help="Legacy single-task scheduled job key (use with --legacy-scheduled)",
    )
    parser.add_argument(
        "--legacy-scheduled",
        action="store_true",
        help="Use legacy single-task ScheduledDQRunner instead of pipeline monitor",
    )
    parser.add_argument(
        "--check-task",
        nargs="?",
        const="TASK_IQVIA_LAAD_L1",
        default=None,
        metavar="TASK_KEY",
        help="Step 1: check if a pipeline task ran today (default key: TASK_IQVIA_LAAD_L1)",
    )
    parser.add_argument(
        "--run-dq",
        nargs="?",
        const="TASK_IQVIA_LAAD_L1",
        default=None,
        metavar="TASK_KEY",
        help="Step 2: run DQ/DQM checks for a pipeline task",
    )
    parser.add_argument(
        "--force-test",
        action="store_true",
        help="Bypass pipeline order and 'executed today' checks (testing only)",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    if args.check_task is not None:
        task_key = args.check_task or "TASK_IQVIA_LAAD_L1"
        logger.info("Checking task status for %s", task_key)
        report = check_pipeline_task(task_key)
        print_task_status_report(report)
        return

    if args.run_dq is not None:
        task_key = args.run_dq or "TASK_IQVIA_LAAD_L1"
        if args.force_test:
            logger.warning("FORCE TEST mode: skipping pipeline gates for %s", task_key)
        logger.info("Running DQ checks for %s", task_key)
        result = run_task_dq(task_key, force_test=args.force_test)
        print_dq_result(result)
        return

    if args.legacy_scheduled:
        runner = ScheduledDQRunner(job_key=args.job)
        if args.once:
            logger.info("Running single scheduled DQ poll for job=%s", args.job)
            runner.run_once()
            return
        runner.run_forever()
        return

    if args.scheduled or args.pipeline:
        monitor = PipelineMonitor(pipeline_key=args.pipeline)
        if args.once:
            logger.info("Running single pipeline poll%s", f" for {args.pipeline}" if args.pipeline else "")
            monitor.run_once()
            return
        monitor.run_forever()
        return

    monitor = MonitoringEventLoop()
    if args.once:
        logger.info("Running single poll cycle")
        monitor.run_once()
        return
    monitor.run_forever()


if __name__ == "__main__":
    main()
