# Software-Defined SDN Controller & Load Balancer

A custom Software-Defined Networking (SDN) Control Plane and Layer 4 Round-Robin Load Balancer built from scratch in Python using low-level Socket Programming and active Thread Concurrency. 

## Architectural Design
The architecture separates traffic routing from server state monitoring to achieve zero-downtime failovers:

1. **Control Plane Daemon Thread:** Performs passive HTTP polling health checks on registered nodes.
2. **Data Plane Handler Thread:** Accepts incoming client sockets and dynamically encapsulates and tunnels incoming socket traffic to the chosen backend server.
3. **Round-Robin Scheduler:** Distributes requests evenly across all active servers, dynamically adjusting when servers drop offline.

## Setup & Testing Instructions

### 1. Launch Server Cluster Node Farms
Open three terminals to host three virtual server instances locally:
```bash
python server.py 8001
python server.py 8002
python server.py 8003

### 2. Launch Centralized SDN Controller
python controller.py

### 3. Verify Load-Balancing & Failover Orchestration
curl [http://127.0.0.1:8000](http://127.0.0.1:8000)

Terminate any node (Ctrl+C on port 8001) to verify that the controller handles the active failover transparently and keeps routing traffic without disruption.
