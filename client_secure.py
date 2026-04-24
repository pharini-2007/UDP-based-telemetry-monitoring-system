import platform
import socket
import json
import psutil
import time
import sys
from cryptography.fernet import Fernet


def get_key():
    with open("secret.key", "rb") as key_file:
        key = key_file.read()
    return key

def init_client(server_ip: str, server_port: int, number_of_packets: int)->None:
    #Client Initialization
    client_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    client_ip = socket.gethostbyname(socket.gethostname())
    print(f"Telemetry Client is running on {client_ip} and sending data to {server_ip} port", server_port)
    cryptographer = Fernet(get_key())
    
    #Main Loop to send data to server begins here, the client will keep sending data until it has sent the specified number of packets
    for sequence_number in range(1, number_of_packets + 1):
        data = {
            "method": "PUT",
            "sequence_number": sequence_number,
            "os_name": platform.platform(),
            "max_cpu_core": psutil.cpu_count(logical=True),
            "max_memory": psutil.virtual_memory().total//(1024*1024),
            "current_cpu_utilisation": psutil.cpu_percent(interval=1),
            "current_memory_utilisation": psutil.virtual_memory().used//(1024*1024)
         }
        #Convert the data from a Python dictionary to JSON format and encode it before sending it to the server
        secure_data = cryptographer.encrypt(json.dumps(data).encode())
        client_socket.sendto(secure_data, (server_ip, server_port))
        print("sent packet with sequence number", sequence_number)
        time.sleep(1)
    
    data = {
        "method": "GET",
        "sequence_number": number_of_packets + 1
    }
    secure_data = cryptographer.encrypt(json.dumps(data).encode())
    client_socket.sendto(secure_data, (server_ip, server_port))
    server_respone, _ = client_socket.recvfrom(1024)
    decrypted_response = cryptographer.decrypt(server_respone)
    server_data = json.loads(decrypted_response.decode())
    print("Received telemetry data from server:")
    print("*"*50)
    print("Client ID:", server_data["ID"])
    print("System Platform:", server_data["os_name"])
    print("Max CPU Core:", server_data["max_cpu_core"])
    print("Max Memory (MB):", server_data["max_memory"])
    print("Average CPU Utilisation (%): {:.2f}".format(server_data["average_cpu_utilisation"]))
    print("Average Memory Utilisation (MB):", int(server_data["average_memory_utilisation"]))
    print("Max CPU Utilisation (%): {:.2f}".format(server_data["max_cpu_utilisation"]))
    print("Max Memory Utilisation (MB):", server_data["max_memory_utilisation"])
    print("Total Packets Receieved by Server:", server_data["packet_count"])
    print("Dropped Packets:", server_data["dropped_packets"])
    print("Dropped  Packet Percentage: {:.2f}".format((server_data["dropped_packets"] / number_of_packets) * 100), "%")
    print("*"*50)
    
    client_socket.close()

if __name__ == "__main__":
    if len(sys.argv) < 4:
        print("Usage: python client.py <server_ip> <server_port> <number_of_packets>")
        sys.exit(1)
    server_ip = sys.argv[1]
    server_port = int(sys.argv[2])
    number_of_packets = int(sys.argv[3])
    init_client(server_ip, server_port, number_of_packets)