# Home Assistant coordinator network pilot

This source-checkout experiment connects Home Assistant's real
DataUpdateCoordinator and CoordinatorEntity availability property to the
pinned python-kasa legacy TCP transport through Toxiproxy. The energy
peer is synthetic and every network endpoint is loopback-only.

Build the trusted pinned Toxiproxy executable following the
[network pilot instructions](../network-chaos/README.md). On Linux or
macOS, from the repository root:

    export FIXTUREKIT_TOXIPROXY="/absolute/path/to/toxiproxy-server"
    uv run --no-project --python 3.13 --with homeassistant==2025.12.5 --with python-kasa==0.13.0 --with iot-fixturekit==0.1.0a7 python -m unittest discover -s examples/ha-network -v

For both a timeout and a disconnected proxy, the tests check:

- Initial successful refresh with 12500 mW.
- UpdateFailed and unavailable entity after the failed refresh.
- Last good coordinator data retained while unavailable.
- Same client and coordinator recover on the next explicit refresh,
  with a fresh 25000 mW reading.
- Listener receives the successful, unavailable, and recovered states in order.

The update adapter is a small synthetic example, not Home Assistant's
bundled TP-Link integration. No physical device, discovery, entity
registry persistence or real installation is exercised. The first two tests
use explicit refresh calls and retry_count=0. A third test uses a real
EntityPlatform, loaded temporary registries and a two-second coordinator
poll interval. It observes state_changed events for 12500 mW, unavailable
and 25000 mW, without explicit refresh after initial setup. Entity removal
clears the state and stops subsequent peer requests.
Run the three-case Studio report with the same pinned proxy:

    python3 -m examples.studio.run_all --scope ha-network --check
    python3 -m examples.studio.run_all --scope ha-network --output-dir studio-ha-network

The explicit scope generates JSON, offline HTML and a SHA-256 manifest.
It is not part of the default all scope or recorded demo.
