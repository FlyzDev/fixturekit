# Experimental HA candidate inputs

These are universal uv 0.13.12 exports for Python >=3.14.2 within the
tested 3.14 series, from the HA Network and Cosa direct pins. They retain
the original PyPI archive hashes for habluetooth 7.2.2 and PyRIC 0.1.6.3.

Do not install these files directly as accepted runtime locks. The
fixed-source probe builds those two wheels locally with locked build
dependencies and writes separate scratch requirements with the observed
wheel hashes. See ../locks/README.md. No binary is included, and an
observed wheel hash is not independent build attestation. The candidate
probe is an experimental CI job, not the default Studio path.
