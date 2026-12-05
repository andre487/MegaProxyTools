# Configuration contract review

Reviewed against andre487/MegaProxyConfig commit
`faa146a03b004287ebd39ea2e6a51a9ea235e080` (version 9).

- The vendored shared schema and LICENSE are pinned with SHA-256 hashes.
- Imports and persisted configurations accept v9 only, including the legacy schema ID.
- Known transports are validated strictly; unknown transports are skipped with a warning.
  HTTPS and SOCKS5 are supported. Platform extensions and unsupported common fields
  are reported without their contents and discarded, including transport preferences,
  DNS, fingerprints, failover and IPv6 routing permissions.
- Matching IDs retain order and omitted profile metadata. Proxy credentials omitted
  from a replacement profile are cleared. Subscription download passwords keep their
  distinct same-source/account preservation rule.
- Active selection, including null, survives manual imports and refreshes. The CLI
  resolves null to the first profile when executing; it has no Direct/System mode.
- Subscription snapshots enforce ownership conflicts, remove missing owned profiles,
  retain local profiles and preserve local download credentials and scheduling options.
  Source replacement, fallback order and atomic rollback follow the delivery protocol.
- Manual refresh works while paused. Local status exposes timestamps, source index and
  generic errors. Scheduled refresh happens at command startup, no more than hourly;
  it does not run a daemon. Existing child processes retain their inherited settings.
- Child programs interpret proxy environment variables themselves. This client cannot
  enforce routing, IPv6 destination restrictions or protocol preferences in them.
- There is no export command or application release version; requests currently send
  `X-MegaProxy-Client: megaproxy_tools` and `X-MegaProxy-Version` containing the source commit’s Unix timestamp in seconds.

No newer shared semantics were found here that require changing MegaProxyConfig.
The previous omitted-proxy-password preservation policy contradicted the current
contract and was removed rather than proposed upstream.
