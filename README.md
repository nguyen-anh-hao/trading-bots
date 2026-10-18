# trading-bots

## Purpose

Generates trading traffic and liquidity for testing: a multi-persona Python noise trader and a C++ market maker that exercise the exchange end to end. It is a simulator and load-testing tool, not a production trading client. It never touches funds that matter and exists to expose latency, coverage gaps and backpressure.

## Domain knowledge

The simulator creates fresh accounts through the public registration endpoint and issues several permission-scoped keys per account, then signs requests with each key's secret. It deliberately avoids the seeded demo key and the demo account identifiers, so test traffic cannot be confused with fixtures. Every persona is isolated by account, which means one persona's rejections or cancellations never affect another's balances.

Eight weighted behaviors produce the flow: gambling dominates, followed by market making, momentum, mean reversion, fear and panic bursts, spoofing and order churn. Order arrivals follow a Poisson process, so inter-arrival times are exponential rather than fixed. Before trading, each account seeds cash, stock and two-sided quotes, because market orders need a non-empty book to fill.

Market orders carry a reference price even though matching ignores it, because the order record persists a numeric price and the schema expects one. A missing book produces a legitimate rejection rather than a retry storm. The smoke mode walks every REST group and the WebSocket snapshot, then exits non-zero if any required coverage is missing.

Cancelling or modifying an order that already filled returns not found, and the gateway returns 429 under rate limiting; both are expected outcomes rather than failures. Locust reports HTTP metrics through the custom transport so only transport and server errors count as failures, and WebSocket frames are reported as separate request names.

## Decisions and consequences

**Synthetic monitoring and load testing in one tool.** The same personas can verify endpoint coverage and sustain load. The benefit is one codebase and one configuration; the cost is a fairly large surface that must track every API change.

**Poisson arrivals with weighted personas.** Traffic looks retail-like instead of a uniform loop, which makes latency and queueing more realistic. The cost is non-deterministic runs, so smoke mode exists as the deterministic gate.

**Per-persona account and key isolation.** Balances and permissions cannot leak between simulated users, and permission failures are exercised naturally. The cost is more accounts and keys to create and clean up.

**Pluggable strategy registry.** New behaviors are added without touching the runner. The cost is that every strategy must understand expected rejections, or it will misreport them as errors.

**A separate C++ market maker.** The quote engine can run at low latency and stress the matching path differently from Python clients. The cost is a second client implementation with its own build and configuration.

## Operations and known limits

The edge must be running before the simulator starts, and the smoke mode exits non-zero when coverage is incomplete. Default accounts, keys, cash and stock amounts are development values; a run against a shared environment creates real registered accounts. The C++ market maker builds separately through CMake and quotes symmetrically around the mid price.

When Docker Desktop runs on Windows but Locust runs inside WSL, localhost may resolve to the WSL namespace instead of the published port; passing the Windows host address fixes it. Running Locust under WSL can also freeze on stdin, so redirecting stdin from the null device is part of the documented invocation. The Python suite has no CI workflow, so tests run locally.

Rate limiting is per client IP, which means many simulated personas behind one address share a budget. The bot treats 429 as backpressure with jittered retries, but a high bot count can still starve itself. Cleanup on interrupt bulk-cancels open orders, and the coverage report is the record of what was exercised.

## Future direction

Business: richer market microstructure scenarios, including auctions and halts, would make the simulation more realistic.

Technical: asynchronous clients capable of tens of thousands of orders per second, historical level-three replay, and packet-level injection for line-rate testing. Multi-connection WebSocket load is the next increment.

Boundaries: the simulator may split into a coverage checker and a pure load generator if the two goals keep diverging.
