# Network chaos pilot

This optional example uses [Shopify Toxiproxy](https://github.com/Shopify/toxiproxy)
v2.13.0 (MIT, copyright 2014 Shopify) to exercise real TCP transport faults
against an exclusively synthetic HTTP sensor on loopback. It is not a
general network manipulation tool or part of the released FixtureKit core.

The tests verify a downstream latency of 400 ms (minimum observed delay
300 ms), a blocked response triggering a client read timeout, and disabled
proxy connection failure. Each test checks a successful read before the
fault and the same projected response after recovery. HTTP/1.1 keeps the
synthetic connection open so a blocked response tests a timeout rather
than an immediate remote disconnect.

## Reproduce

Use a disposable directory, Git, Go 1.27.1 and Python 3.12 or newer.
From the FixtureKit repository root, fetch the pinned upstream tag into a
new directory:

    git clone --depth 1 --branch v2.13.0 https://github.com/Shopify/toxiproxy.git toxiproxy-pilot
    git -C toxiproxy-pilot rev-parse HEAD

Verify that the revision is `ff428b0e2c46af894c55711c2a3e427fce6b1ef2`.
Then build the binary from that checkout:

    (cd toxiproxy-pilot && go build -trimpath -o ../toxiproxy-server ./cmd/server)
    python -m pip install iot-fixturekit==0.1.0a9 python-kasa==0.13.0
    FIXTUREKIT_TOXIPROXY="$PWD/toxiproxy-server" python -m unittest discover -s examples/network-chaos -v

The test starts and stops its own proxy subprocess and synthetic HTTP
server. API, listener and upstream are loopback-only. API authentication
uses a temporary random token; no real account or device is accessed.
A small race exists between selecting an ephemeral API port and binding it;
the test authenticates to the process it starts and fails on an occupied
or unexpected endpoint. Tests require local TCP sockets and are not an
OS-level network sandbox. Do not point the example at a production proxy.

No upstream code is bundled. The MIT license is retained in the upstream
checkout. The source build reports version "git"; the exact source revision,
not that binary version string, identifies the evaluated release.
The original pilot uses Python's HTTP client; additional tests exercise
the pinned python-kasa IoT protocol and XOR TCP transport against a
synthetic loopback peer. No Home Assistant or physical device is involved.
Timing is a fault assertion, not a performance benchmark. Studio scenario
integration and real consumer resilience testing remain separate steps.

## Optional Studio report

From the repository root, with the trusted pinned binary and released package installed:

    FIXTUREKIT_TOXIPROXY="$PWD/toxiproxy-server" python examples/network-chaos/run_report.py > network-chaos.json
    python -m examples.studio.render_report network-chaos.json > chaos-dashboard.html

The report contains only three fixed case identifiers and pass/fail/error outcomes;
no raw payloads, paths, ports, tokens, or tracebacks are serialized. The runner
returns 0/1/2 for pass/fail/error respectively. The offline viewer can combine
this report with other reports supplied explicitly. The unified runner and collector support the explicit network scope; the default
all scope and 36-check recorded demo remain unchanged. See the [Studio instructions](../studio/README.md).

## Kasa transport resilience

The same pinned proxy also exercises python-kasa 0.13.0 with a bounded
synthetic legacy TCP energy peer. Five tests verify downstream latency,
read timeout, and disconnect, then a fresh projected energy value using
the same client after fault removal. Three tests use retry_count=0; two
additional timeout tests use retry_count=1 and count real requests at the
peer to verify retry recovery and exhaustion. The recovery test observes
the pinned transport reset before clearing the fault during retry backoff.
Discovery, other transports, firmware and Home Assistant entity
availability are not evaluated.

    FIXTUREKIT_TOXIPROXY="$PWD/toxiproxy-server" python -m unittest discover -s examples/network-chaos -p test_kasa_network.py -v

Use the explicit kasa-network scope for its five-case Studio report:

    FIXTUREKIT_TOXIPROXY="$PWD/toxiproxy-server" python -m examples.studio.run_all --scope kasa-network --output-dir studio-kasa-network

The default and original network scope totals remain unchanged.
