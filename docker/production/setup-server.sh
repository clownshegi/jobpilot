#!/bin/sh
# Prepares a fresh Ubuntu server for docker-compose.prod.yml. Run once, as root:
#   sudo sh docker/production/setup-server.sh
# It can also be pasted as the cloud-init script when the server is created.
set -eu
export DEBIAN_FRONTEND=noninteractive

# Oracle Cloud's Ubuntu images reject everything except SSH in iptables, on top of the network's own
# firewall. Open the web ports before Docker adds its rules, so only these are saved.
if [ -f /etc/iptables/rules.v4 ]; then
    for rule in "tcp 80" "tcp 443" "udp 443"; do
        set -- $rule
        iptables -C INPUT -p "$1" --dport "$2" -j ACCEPT 2>/dev/null || iptables -I INPUT -p "$1" --dport "$2" -j ACCEPT
    done
    if ! command -v docker >/dev/null; then
        netfilter-persistent save
    fi
fi

# Building the front end peaks above what a small server has free; swap keeps the build from being killed.
if [ "$(swapon --noheadings --show | wc -l)" -eq 0 ]; then
    fallocate -l 2G /swapfile
    chmod 600 /swapfile
    mkswap /swapfile
    swapon /swapfile
    echo '/swapfile none swap sw 0 0' >> /etc/fstab
fi

# Docker Engine and the Compose plugin from Docker's own apt repository.
if ! command -v docker >/dev/null; then
    apt-get update
    apt-get install -y ca-certificates curl git
    install -m 0755 -d /etc/apt/keyrings
    curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
    . /etc/os-release
    echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu $VERSION_CODENAME stable" \
        > /etc/apt/sources.list.d/docker.list
    apt-get update
    apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
fi

docker compose version
