# vpc-project - Linux VPC demo (namespaces, bridges, veth, NAT, firewall)

## Overview
This project demonstrates building a mini VPC on a single Linux host using native networking tools.
It provides a small Python CLI (`vpcctl.py`), a demo script, an apply-policy helper, and a cleanup script.

## Requirements
- Linux (Ubuntu/Debian/CentOS)
- Python 3
- iproute2 (`ip`), iptables
- sudo/root privileges

## Quick demo
1. Unzip and `cd vpc-project`
2. Run demo: `make demo` (you'll be asked for your sudo password)
3. Review output. To apply firewall policy: `sudo python3 apply_policy.py policy.json ns-public`
4. Cleanup: `./cleanup.sh`

## Files
- `vpcctl.py` - small CLI to create/delete VPC and add subnets (stores state in /var/lib/vpcctl)
- `demo_vpc.py` - demo flow for one VPC with 2 subnets (public/private)
- `apply_policy.py` - apply JSON-based ingress rules inside a namespace
- `policy.json` - example policy
- `cleanup.sh` - best-effort cleanup of created resources
- `Makefile` - shortcuts for demo and cleanup

## Notes
- The scripts are intentionally simple for learning. They use `sudo` and assume /var/lib/vpcctl is writable.
- CIDR parsing is simplistic (works with /24 demo networks). Production-ready tooling would validate CIDRs and be more robust.
- Always inspect what a script will do before running it with sudo.
