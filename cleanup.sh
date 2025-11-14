#!/usr/bin/env bash
set -e
echo "Cleaning up vpc resources (best-effort)..."
S="/var/lib/vpcctl"
if [ -d "$S" ]; then
  for f in "$S"/*.json; do
    [ -e "$f" ] || continue
    name=$(basename "$f" .json)
    echo "Cleaning VPC: $name"
    # attempt to delete recorded namespaces
    subs=$(jq -r '.subnets[]?.name' "$f" 2>/dev/null || true)
    for ns in $subs; do
      echo "Deleting namespace $ns"
      sudo ip netns del "$ns" || true
    done
    br=$(jq -r '.bridge' "$f" 2>/dev/null || true)
    if [ -n "$br" ] && ip link show "$br" >/dev/null 2>&1; then
      sudo ip link set "$br" down || true
      sudo ip link delete "$br" type bridge || true
    fi
    rm -f "$f" || true
  done
fi
# best effort: delete demo names if still present
for ns in ns-public ns-private; do
  sudo ip netns del $ns || true
done
for v in vp-ns-public vp-ns-private vp-ns_private vp-nspublic vp-br-public vp-br-private; do
  sudo ip link del $v || true
done
sudo ip link set br-demo1 down 2>/dev/null || true || true
sudo ip link delete br-demo1 type bridge 2>/dev/null || true || true
echo "Removing iptables rules for demo subnets (best-effort)..."
# remove NAT for 10.0.1.0/24 if exists
sudo iptables -t nat -D POSTROUTING -s 10.0.1.0/24 -o eth0 -j MASQUERADE 2>/dev/null || true
sudo iptables -D FORWARD -i eth0 -o br-demo1 -m state --state RELATED,ESTABLISHED -j ACCEPT 2>/dev/null || true
sudo iptables -D FORWARD -i br-demo1 -o eth0 -j ACCEPT 2>/dev/null || true
echo "Cleanup finished."
