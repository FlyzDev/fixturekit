# Security policy

IoT FixtureKit is experimental alpha software. It has not received an independent security audit.

## Reporting a suspected vulnerability

Do not include raw device diagnostics, credentials, personal information,
or real device identifiers in public issues, pull requests, or logs.
Use GitHub's private vulnerability reporting form:
https://github.com/FlyzDev/fixturekit/security/advisories/new
Use a minimal synthetic reproduction whenever possible.

No response time or security support commitment is currently offered.

## Security boundaries

FixtureKit performs local projection and heuristic fixture checks. It is
not a complete anonymizer, privacy guarantee, or replacement for a
general-purpose secret scanner. A clean audit does not authorize sharing
a fixture. Review input policies and output manually before sharing.

Do not run untrusted code on a personal self-hosted runner.

See [THREAT_MODEL.md](THREAT_MODEL.md) for the current first-party trust
boundary and resource-limit review, including residual risks.
