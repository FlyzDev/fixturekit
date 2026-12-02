# Experimental HA candidate inputs

These are universal uv 0.13.12 exports for Python >=3.14.2 within the
tested 3.14 series, from the Climate, HA Network and Cosa direct pins. They retain
the original PyPI archive hashes for habluetooth 7.2.2 and PyRIC 0.1.6.3.

Do not install these files directly as accepted runtime locks. The
fixed-source probe builds those two wheels locally with locked build
dependencies and writes separate scratch requirements with the observed
wheel hashes. See ../locks/README.md. No binary is included, and an
observed wheel hash is not independent build attestation. The candidate
probe remains experimental; the Linux/macOS Studio CLI uses it by
default for HA scopes. Windows consumers use direct pins.

The probe also records toolchain-evidence.json with source revision,
OS/architecture, Python ABI, uv/compiler versions, macOS SDK where
applicable, and hashes of the fixed input files and generated locks.
This unsigned observation does not attest to trusted toolchain
provenance or guarantee portability across all hosts.
