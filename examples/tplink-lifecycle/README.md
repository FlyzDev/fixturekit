# Research-only built-in TP-Link switch lifecycle pilot

This isolated synthetic experiment is not in the accepted Studio catalog
or default CI. The current research test requires the pre-release Home
Assistant and official pytest-homeassistant 2026.12.0b6, the exact
bundled TP-Link pin python-kasa[speedups]==0.13.0, PyAV 19.0.2 and Pillow
13.0.0. It explicitly rejects the historical affected stable environment.
The stable Studio environment remains unchanged.

The real config entry, Device.connect, legacy XOR TCP transport,
TPLinkDataUpdateCoordinator, TPLinkSwitch, state registry, switch service
and entry unload are exercised. The peer binds only to loopback, rejects
unknown commands and returns fixed synthetic device information. The
test enables sockets with the harness fixture and restricts hosts to
127.0.0.1. Discovery is mocked to prevent broadcasts; platform forwarding
is limited to the switch platform; network, ffmpeg and stream are marked
loaded rather than exercising their startup. The test does not validate
other TP-Link platforms, discovery, media, physical devices, modern Tapo
protocols or all installation dependencies. Unload leaves an unavailable
restored state, and the peer must receive no requests for six seconds
(longer than the five-second normal polling interval).

## Historical stable blocker and pre-release candidate

The real config-flow import also requires ffmpeg and stream dependencies.
The observed HA 2026.11.3 stream manifest pins av==19.0.0, which uv
reported as yanked because of a double-free during audio decoding with
custom channel layouts. The disposable exploratory environment also
required PyTurboJPEG==1.8.3, ha-ffmpeg==3.2.2 and numpy==2.3.2. It was not
a fully hash-locked or audited environment. No media was decoded.
Do not install this dependency set as an accepted runtime or override
Home Assistant's exact dependency pin. This pilot is recorded for
engineering feasibility only; no installation recipe or CI promotion
is provided until a compatible non-yanked upstream dependency set is
verified and audited.

Local macOS Python 3.14.7 exploratory result: 1 passed, 5 deprecation
warnings, 6.36 seconds. The seven observations are stages of one test,
not seven independently executed cases. This does not close the
independent review or bundled integration acceptance gates.

## Checkpoint 177: upstream remediation candidate

On 2026-12-02 PyPI still reported 2026.11.3 as the latest stable HA
and matching official harness, but both 2026.12.0b6 distributions were
published. The b3, b5 and b6 tagged stream manifests pin av==19.0.2
and TP-Link pins python-kasa[speedups]==0.13.0. PyPI metadata confirmed
that av 19.0.2 and both b6 distributions were not wholly yanked.
The historical stable av 19.0.0 pin remains yanked.

A separate disposable Python 3.14.7 macOS environment resolved the
official beta harness and manifest pins without dependency overrides.
The exact installed 132-distribution inventory was scanned by
pip-audit 2.10.1 with complete coverage and zero known findings.
The scoped real switch lifecycle passed in 7.87 seconds; upstream
deprecation warnings remain. This is a first-party pre-release
experiment, not an accepted fully locked environment. No discovery,
media, physical-device or unrelated platform acceptance is claimed.
Stable release and full dependency locking are still required before
promotion; no existing stable pins or Studio catalog are changed.

Upstream references:
- https://github.com/home-assistant/core/blob/2026.12.0b6/homeassistant/components/stream/manifest.json
- https://github.com/home-assistant/core/blob/2026.12.0b6/homeassistant/components/tplink/manifest.json
- https://pypi.org/project/av/19.0.2/
