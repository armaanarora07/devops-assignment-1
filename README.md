# Containerized Web App — Setup & Run Guide

---

## 1. Find your host network interface and subnet

Run this on your Linux host to find your active interface:

```bash
ip addr show
```

Look for something like `eth0` or `ens33` with your LAN IP (e.g. 192.168.1.x).
Note the interface name — you'll need it below.

---

## 2. Create the Macvlan network (run ONCE, before compose up)

Replace `eth0` with your actual interface name.
Replace the subnet/gateway to match your actual LAN.

```bash
docker network create \
  --driver macvlan \
  --subnet=192.168.1.0/24 \
  --gateway=192.168.1.1 \
  --opt parent=eth0 \
  macvlan_net
```

> **What is macvlan?**
> Macvlan gives each container its own MAC address and a real IP on your LAN —
> as if it were a physical device. Other machines on the network can reach
> containers directly by their IP.
>
> **Host isolation issue (important!):**
> With macvlan, the HOST machine cannot communicate with the containers
> directly (Linux kernel restriction). To fix this, create a macvlan interface
> on the host itself:
> ```bash
> ip link add macvlan_host link eth0 type macvlan mode bridge
> ip addr add 192.168.1.100/32 dev macvlan_host
> ip link set macvlan_host up
> ip route add 192.168.1.101/32 dev macvlan_host
> ip route add 192.168.1.102/32 dev macvlan_host
> ```

---

## 3. Build and start everything

```bash
docker compose up --build -d
```

---

## 4. Verify containers are running

```bash
docker compose ps
docker network inspect macvlan_net
```

---

## 5. Test the API (from another machine on LAN, or with host workaround above)

```bash
# Health check
curl http://192.168.1.102:8000/health

# Insert a record
curl -X POST http://192.168.1.102:8000/records \
  -H "Content-Type: application/json" \
  -d '{"name": "test", "value": "hello world"}'

# Fetch all records
curl http://192.168.1.102:8000/records
```

---

## 6. Test volume persistence

```bash
# Step 1: Insert some data (curl command above)
# Step 2: Stop and remove containers (NOT the volume)
docker compose down

# Step 3: Bring them back up
docker compose up -d

# Step 4: Fetch records — data should still be there
curl http://192.168.1.102:8000/records
```

---

## 7. Screenshot checklist (for report)

- [ ] `docker network inspect macvlan_net`
- [ ] `docker inspect postgres_db` and `docker inspect fastapi_backend` → check IP addresses
- [ ] Volume persistence test (data survives container restart)
- [ ] `docker images` → image sizes before and after multi-stage build

---

## Macvlan vs Ipvlan — Quick Comparison

| Feature | Macvlan | Ipvlan (L2) |
|---|---|---|
| Each container gets | Unique MAC + IP | Same MAC, unique IP |
| Works with strict switches | ❌ (MAC filtering issues) | ✅ |
| Host ↔ Container | ❌ (isolation issue) | ❌ (same issue) |
| Use case | Full LAN presence | Environments with MAC restrictions |
