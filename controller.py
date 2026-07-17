import socket
import threading
import time
import urllib.request

# Global configuration: Server Node registry
NODES = [
    {"host": "127.0.0.1", "port": 8001, "healthy": True, "active_connections": 0},
    {"host": "127.0.0.1", "port": 8002, "healthy": True, "active_connections": 0},
    {"host": "127.0.0.1", "port": 8003, "healthy": True, "active_connections": 0}
]

CONTROLLER_PORT = 8000
NODE_LOCK = threading.Lock()  # Ensures thread safety across connection metrics
ROUND_ROBIN_INDEX = 0

def check_node_health():
    """Background Daemon Thread: Active Health Monitoring"""
    global NODES
    while True:
        for node in NODES:
            url = f"http://{node['host']}:{node['port']}/health"
            try:
                # Perform a fast timeout HTTP request
                with urllib.request.urlopen(url, timeout=1) as response:
                    is_healthy = response.status == 200
            except Exception:
                is_healthy = False
            
            with NODE_LOCK:
                if node["healthy"] != is_healthy:
                    status = "ONLINE" if is_healthy else "OFFLINE"
                    print(f"[*] STATUS ALERT: Node {node['host']}:{node['port']} has transitioned {status}")
                node["healthy"] = is_healthy
                
        time.sleep(3)  # Poll health states every 3 seconds

def get_next_healthy_node():
    """Implements a round-robin scheduling algorithm over healthy nodes"""
    global ROUND_ROBIN_INDEX, NODES
    with NODE_LOCK:
        healthy_nodes = [n for n in NODES if n["healthy"]]
        if not healthy_nodes:
            return None
        
        # Round Robin calculation
        node = healthy_nodes[ROUND_ROBIN_INDEX % len(healthy_nodes)]
        ROUND_ROBIN_INDEX += 1
        return node

def handle_client(client_socket):
    """Data Plane forwarder: Tunneling traffic between Client and dynamic Target Nodes"""
    target_node = get_next_healthy_node()
    if not target_node:
        # Graceful failure response if all backend application layers are down
        fail_response = b"HTTP/1.1 503 Service Unavailable\r\n\r\nAll backend nodes are currently offline."
        client_socket.sendall(fail_response)
        client_socket.close()
        return

    # Increment metric tracking
    with NODE_LOCK:
        target_node["active_connections"] += 1

    try:
        # Receive the client's HTTP raw header payload
        client_data = client_socket.recv(4096)
        if len(client_data) > 0:
            # Open direct socket to selected back-end node
            node_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            node_socket.connect((target_node["host"], target_node["port"]))
            
            # Forward client raw payload request upstream
            node_socket.sendall(client_data)
            
            # Receive node response payload and push downstream back to client
            node_response = node_socket.recv(4096)
            client_socket.sendall(node_response)
            
            node_socket.close()
            print(f"[+] Routed connection downstream -> Client TCP session forwarded to port: {target_node['port']}")
    except Exception as e:
        print(f"[-] Route Failure: {e}")
    finally:
        with NODE_LOCK:
            target_node["active_connections"] -= 1
        client_socket.close()

def main():
    # 1. Spawn Active Out-of-band Health Check Daemon thread
    health_thread = threading.Thread(target=check_node_health, daemon=True)
    health_thread.start()

    # 2. Boot Control plane server bind socket
    controller_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    controller_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    
    try:
        controller_socket.bind(('127.0.0.1', CONTROLLER_PORT))
        controller_socket.listen(100)
        print("="*60)
        print(f"  SDN CONTROLLER & ROUND-ROBIN LOAD BALANCER ONLINE ON PORT {CONTROLLER_PORT}  ")
        print("="*60)
        
        while True:
            client_conn, client_addr = controller_socket.accept()
            # Handle client processing asynchronously
            client_thread = threading.Thread(target=handle_client, args=(client_conn,))
            client_thread.start()
    except KeyboardInterrupt:
        print("\n[-] Shutdown ordered by administrator.")
    finally:
        controller_socket.close()

if __name__ == '__main__':
    main()
