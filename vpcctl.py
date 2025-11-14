#!/usr/bin/env python3
"""vpcctl.py - simple Python CLI to create/manage Linux-based VPCs (namespaces, bridges, veths).
NOTE: This script assumes it's run on Linux and will use sudo for privileged commands where needed.
"""
import argparse, subprocess, sys, json, os, shlex

SUDO = "sudo"

def run(cmd, check=True):
    # run command via shell for convenience
    full = cmd if cmd.strip().startswith('sudo') else f"{SUDO} {cmd}"
    print(f"$ {full}")
    res = subprocess.run(full, shell=True)
    if check and res.returncode != 0:
        raise SystemExit(f"Command failed: {full}")
    return res.returncode

def create_vpc(name, cidr):
    br = f"br-{name}"
    print(f"Creating VPC '{name}' -> bridge {br}, CIDR {cidr}")
    run(f"ip link add name {br} type bridge || true")
    run(f"ip link set {br} up")
    # store state in /var/lib/vpcctl/<name>.json
    state_dir = "/var/lib/vpcctl"
    run(f"mkdir -p {state_dir}")
    state = {"name": name, "bridge": br, "cidr": cidr, "subnets": []}
    with open(os.path.join(state_dir, f"{name}.json"), 'w') as f:
        json.dump(state, f)
    print("VPC created (bridge up).")

def add_subnet(vpc_name, subnet_name, cidr):
    state_dir = "/var/lib/vpcctl"
    path = os.path.join(state_dir, f"{vpc_name}.json")
    if not os.path.exists(path):
        raise SystemExit("VPC not found. Create the VPC first.")
    with open(path) as f:
        state = json.load(f)
    br = state['bridge']
    ns = subnet_name
    # derive gateway as .1 if /24, else simple fallback
    if cidr.endswith('/24') and cidr.count('.')==3:
        gateway = cidr.replace('0/24','1/24').split('/')[0]  # fragile but ok for demo
    else:
        gateway = cidr.split('/')[0]  # fallback
    # interface naming
    veth_ns = f"v-{ns}"
    veth_br = f"vp-{ns}"
    print(f"Adding subnet {ns} ({cidr}) to VPC {vpc_name} on bridge {br}")
    run(f"ip netns add {ns} || true")
    run(f"ip link add {veth_ns} type veth peer name {veth_br} || true")
    run(f"ip link set {veth_ns} netns {ns}")
    run(f"ip link set {veth_br} master {br}")
    run(f"ip link set {veth_br} up")
    run(f"ip netns exec {ns} ip link set {veth_ns} up")
    # assign a .10 address for host in namespace
    ip_addr = cidr.replace('0/24','10/24').split('/')[0]
    run(f"ip netns exec {ns} ip addr add {ip_addr}/24 dev {veth_ns} || true")
    run(f"ip netns exec {ns} ip route add default via {gateway} || true")
    # add gateway IP to bridge if not present
    run(f"ip addr add {gateway}/24 dev {br} || true")
    # save state
    state['subnets'].append({"name": ns, "cidr": cidr, "ip": ip_addr, "gateway": gateway})
    with open(path, 'w') as f:
        json.dump(state, f)
    print(f"Subnet {ns} added.")

def delete_vpc(vpc_name):
    state_dir = "/var/lib/vpcctl"
    path = os.path.join(state_dir, f"{vpc_name}.json")
    if not os.path.exists(path):
        print("VPC state not found; attempting best-effort cleanup by name.")
    else:
        with open(path) as f:
            state = json.load(f)
        # delete subnets
        for s in state.get('subnets', []):
            ns = s['name']
            print(f"Deleting namespace {ns}")
            run(f"ip netns del {ns} || true", check=False)
        br = state.get('bridge')
        if br:
            run(f"ip link set {br} down || true", check=False)
            run(f"ip link delete {br} type bridge || true", check=False)
        try:
            os.remove(path)
        except:
            pass
    print('Delete vpc completed (best-effort).')

def list_vpcs():
    state_dir = "/var/lib/vpcctl"
    if not os.path.exists(state_dir):
        print("No VPCs found.")
        return
    for fname in os.listdir(state_dir):
        if fname.endswith('.json'):
            with open(os.path.join(state_dir, fname)) as f:
                s = json.load(f)
            print(json.dumps(s, indent=2))

def main():
    parser = argparse.ArgumentParser(prog='vpcctl')
    sub = parser.add_subparsers(dest='cmd')
    c_create = sub.add_parser('create-vpc')
    c_create.add_argument('name')
    c_create.add_argument('cidr')
    c_add = sub.add_parser('add-subnet')
    c_add.add_argument('vpc')
    c_add.add_argument('subnet_name')
    c_add.add_argument('cidr')
    c_del = sub.add_parser('delete-vpc')
    c_del.add_argument('name')
    c_list = sub.add_parser('list')
    args = parser.parse_args()
    if args.cmd == 'create-vpc':
        create_vpc(args.name, args.cidr)
    elif args.cmd == 'add-subnet':
        add_subnet(args.vpc, args.subnet_name, args.cidr)
    elif args.cmd == 'delete-vpc':
        delete_vpc(args.name)
    elif args.cmd == 'list':
        list_vpcs()
    else:
        parser.print_help()

if __name__ == '__main__':
    main()
