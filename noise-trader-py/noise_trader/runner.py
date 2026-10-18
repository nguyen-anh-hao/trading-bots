"""Process orchestration: provision accounts, start personas and WS listeners."""
from __future__ import annotations

import logging
import sys
import threading
import time

from .bootstrap import provision
from .cli import build_parser, build_settings
from .http_client import HttpTransport
from .market.websocket import MarketStream
from .sim.persona import Persona
from .smoke import smoke_result
from .stats import Stats

log = logging.getLogger(__name__)


def run(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    settings = build_settings(args)
    logging.basicConfig(
        level=getattr(logging, settings.log_level, logging.INFO),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )

    stats = Stats()
    if settings.smoke:
        log.info("starting smoke mode: %s persona(s), %.0fs", settings.num_bots, settings.duration)

    stop_event = threading.Event()
    personas: list[Persona] = []
    streams: list[MarketStream] = []
    worker_threads: list[threading.Thread] = []
    bootstrap_transport: HttpTransport | None = None
    exit_code = 0
    try:
        personas, streams, bootstrap_transport = provision(settings, stats)
        for persona in personas:
            thread = threading.Thread(
                target=persona.run,
                args=(stop_event,),
                name=f"persona-{persona.index}",
                daemon=True,
            )
            thread.start()
            worker_threads.append(thread)

        deadline = time.monotonic() + settings.duration if settings.duration > 0 else None
        last_report = time.monotonic()
        while not stop_event.is_set():
            if deadline is not None and time.monotonic() >= deadline:
                break
            stop_event.wait(0.5)
            if time.monotonic() - last_report >= settings.stats_interval:
                last_report = time.monotonic()
                snap = stats.snapshot()
                log.info(
                    "stats http=%s failures=%s ws_messages=%s accounts=%s",
                    snap["http_total"],
                    snap["http_failures"],
                    snap["ws_messages"],
                    len(personas),
                )
    except KeyboardInterrupt:
        log.info("interrupted; stopping")
    except SystemExit as exc:
        log.error("%s", exc)
        exit_code = 1
    except Exception as exc:
        log.exception("fatal runner error: %s", exc)
        exit_code = 1
    finally:
        stop_event.set()
        for stream in streams:
            stream.stop()
        ws_threads = [thread for thread in threading.enumerate() if thread.name.startswith("ws-")]
        for thread in worker_threads + ws_threads:
            thread.join(timeout=2.0)
        for persona in personas:
            persona.cleanup()
        if bootstrap_transport is not None:
            bootstrap_transport.close()
        if settings.smoke and exit_code == 0:
            exit_code = smoke_result(settings, stats)
        else:
            print(stats.summary())
    return exit_code


def main(argv: list[str] | None = None) -> None:
    sys.exit(run(argv))
