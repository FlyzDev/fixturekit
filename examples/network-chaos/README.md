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
    python -m pip install iot-fixturekit==0.1.0a6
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
The pilot currently uses Python's HTTP client, not a production integration.
Timing is a fault assertion, not a performance benchmark. Studio scenario
integration and real consumer resilience testing remain separate steps.
