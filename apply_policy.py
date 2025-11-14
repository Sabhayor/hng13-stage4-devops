#!/usr/bin/env python3
"""apply_policy.py - apply JSON-based ingress policy to a namespace using iptables.
Usage: sudo python3 apply_policy.py policy.json ns-public
"""
import json, sys, subprocess, os

SUDO = "sudo"

def run(cmd):
    full = cmd if cmd.strip().startswith('sudo') else f"{SUDO} {cmd}"
    print(f"$ {full}")
    rc = subprocess.call(full, shell=True)
    if rc != 0:
        print(f"Warning: command returned {rc}: {full}")

def apply_policy(policy_file, ns):
    with open(policy_file) as f:
        policy = json.load(f)
    # flush existing INPUT rules in the namespace
    run(f"ip netns exec {ns} iptables -F INPUT")
    run(f"ip netns exec {ns} iptables -P INPUT DROP")
    run(f"ip netns exec {ns} iptables -A INPUT -m state --state RELATED,ESTABLISHED -j ACCEPT")
    for rule in policy.get('ingress', []):
        port = rule['port']
        proto = rule.get('protocol', 'tcp')
        action = rule.get('action', 'allow')
        if action == 'allow':
            run(f"ip netns exec {ns} iptables -A INPUT -p {proto} --dport {port} -j ACCEPT")
        else:
            run(f"ip netns exec {ns} iptables -A INPUT -p {proto} --dport {port} -j REJECT")
    print('Policy applied.')

if __name__ == '__main__':
    if len(sys.argv) < 3:
        print('Usage: apply_policy.py policy.json <namespace>')
        sys.exit(1)
    apply_policy(sys.argv[1], sys.argv[2])
