# Research-only built-in TP-Link switch lifecycle pilot

This isolated synthetic experiment is not in the accepted Studio catalog
or default CI. It uses Home Assistant 2026.11.3, its official
pytest-homeassistant 2026.11.3 harness and the exact bundled TP-Link
manifest requirement python-kasa[speedups]==0.12.0 (not the separate
FixtureKit transport pilot's 0.13.0).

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

## Acceptance blocked by upstream media dependency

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
