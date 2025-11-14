#!/usr/bin/env python3
"""demo_vpc.py - demo script that creates a VPC with public & private subnets and runs tests.
Run: sudo python3 demo_vpc.py
"""
import subprocess, time, json, os

SUDO = 'sudo'

def run(cmd, check=True):
    full = cmd if cmd.strip().startswith('sudo') else f"{SUDO} {cmd}"
    print(f"$ {full}")
    res = subprocess.run(full, shell=True)
    if check and res.returncode != 0:
        raise SystemExit(f"Failed: {full}")
    return res.returncode

def main():
    vpc = 'demo1'
    print('\n== Create VPC and bridge ==') 
    run(f"python3 vpcctl.py create-vpc {vpc}")
    print('\n== Add public subnet (10.0.1.0/24) ==')
    run(f"python3 vpcctl.py add-subnet {vpc} ns-public 10.0.1.0/24")
    print('\n== Add private subnet (10.0.2.0/24) ==')
    run(f"python3 vpcctl.py add-subnet {vpc} ns-private 10.0.2.0/24")
    print('\n== Enable ip forwarding and NAT for public subnet ==')
    # enable forwarding
    run('sysctl -w net.ipv4.ip_forward=1')
    # detect default interface for NAT (best-effort)
    iface = os.popen("ip route get 8.8.8.8 | awk '{print $5; exit}'").read().strip() or 'eth0'
    print(f"Detected outbound iface: {iface}")
    run(f"iptables -t nat -A POSTROUTING -s 10.0.1.0/24 -o {iface} -j MASQUERADE")
    run(f"iptables -A FORWARD -i {iface} -o br-{vpc} -m state --state RELATED,ESTABLISHED -j ACCEPT")
    run(f"iptables -A FORWARD -i br-{vpc} -o {iface} -j ACCEPT")
    time.sleep(1)
    print('\n== Test connectivity: ping gateway from namespaces ==') 
    run("ip netns exec ns-public ping -c 2 10.0.1.1", check=False)
    run("ip netns exec ns-private ping -c 2 10.0.2.1", check=False)
    print('\n== Test internet access from public namespace (curl 1.1.1.1) ==') 
    run("ip netns exec ns-public ping -c 2 8.8.8.8", check=False)
    print('\n== Show minimal verification done. You can run apply_policy.py and cleanup.sh as needed. ==\n')


if __name__ == '__main__':
    main()
