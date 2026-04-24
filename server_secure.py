import socket
import json
import sys
from cryptography.fernet import Fernet
'''
   Json Formart for client:
   {
       method: value(GET/PUT),
       sequence_number: value,
       os_name: value,      Use platform.platform() to get the OS name from the platform module
       max_cpu_core: value,
       max_memory: value,
       current_cpu_utilisation: value,
       current_memory_utilisation: value
   }
   Json Formart for Server storage and sending back to client: // this can be ignored for client side stuff
   {
       ID: value,          This is the client ID, which is a combination of the client's IP address and port number
       packet_count: value,
       os_name: value,      Use platform.platform() to get the OS name from the platform module
       max_cpu_core: value,
       max_memory: value,
       current_cpu_utilisation: running value,
       current_memory_utilisation: running value
       max_cpu_utilisation: value,
       max_memory_utilisation: value
   }
'''

def get_key():
    with open("secret.key", "rb") as key_file:
        key = key_file.read()
    return key

def init_server(server_port: int)->None:
    #Server Initialization
    server_socket =  socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    server_socket.bind(('', server_port))
    server_ip = socket.gethostbyname(socket.gethostname())
    print(f"Telemetry Server is listening on {server_ip} port", server_port)
    client_table = dict()
    cryptographer = Fernet(get_key())
    #Main Loop to receive data from client begins here, the server will keep running until it is manually stopped
    while True:
        data, client_address = server_socket.recvfrom(1024)
        #If no data is received, continue to the next iteration of the loop
        if not data:
            continue
        
        #Decode the received data and convert it from JSON format to a Python dictionary
        decrypted_data = cryptographer.decrypt(data)
        data = json.loads(decrypted_data.decode())
        client_id = f"{client_address[0]}:{client_address[1]}"
        print("-"*50)
        print("received data from client", client_id, "with sequence number", data["sequence_number"])
        entry = client_table.get(client_id, None)
        if entry is None:
            #New Client, create a new entry in the client table
            if data["method"] != "PUT":
                print("Client", client_id, "has sent a non-PUT request, but it is not in the client table, ignoring the request")
                continue   
            entry = {
                "ID": client_id,
                "packet_count": 1,
                "os_name": data["os_name"],
                "max_cpu_core": data["max_cpu_core"],
                "max_memory": data["max_memory"],
                "average_cpu_utilisation": data["current_cpu_utilisation"],
                "average_memory_utilisation": data["current_memory_utilisation"],
                "max_cpu_utilisation": data["current_cpu_utilisation"],
                "max_memory_utilisation": data["current_memory_utilisation"]
            }
            print("Client", client_id, "has sent an initial PUT request, creating a new entry in the client table")
            client_table[client_id] = entry
        elif data["method"] == "PUT":
            #Existing Client, update the current data
            entry["packet_count"] += 1
            entry["average_cpu_utilisation"] += data["current_cpu_utilisation"]
            entry["average_memory_utilisation"] += data["current_memory_utilisation"] 
            if data["current_cpu_utilisation"] > entry["max_cpu_utilisation"]:
                entry["max_cpu_utilisation"] = data["current_cpu_utilisation"]
            if data["current_memory_utilisation"] > entry["max_memory_utilisation"]:
                entry["max_memory_utilisation"] = data["current_memory_utilisation"]
                
            print("Client", client_id, "has sent a PUT request, updating the current data")
        else:
            #Existing Client, send back the current data
            print("Client", client_id, "has sent a GET request, sending back the current data")
            final_response = entry.copy()
            final_response["average_cpu_utilisation"] = final_response["average_cpu_utilisation"] / final_response["packet_count"]
            final_response["average_memory_utilisation"] = entry["average_memory_utilisation"] / final_response["packet_count"]
            final_response["dropped_packets"] = (data["sequence_number"] - 1) - final_response["packet_count"]
            final_response_json = json.dumps(final_response)
            secure_response = cryptographer.encrypt(final_response_json.encode())
            server_socket.sendto(secure_response, client_address)
            with open("telemetry.log", "a") as f:
                f.write(final_response_json + "\n")          
            client_table.pop(client_id)




if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python server.py <port>")
        sys.exit(1)
        
    server_port = int(sys.argv[1])
    init_server(server_port)