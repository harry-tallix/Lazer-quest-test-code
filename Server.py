import websockets   # pip install websockets in terminal
import asyncio
import socket
import webbrowser
import threading
import http.server
import socketserver
import json
import random
import time
import math

delay = 75; #Milliseconds

PORT = 7707
HTTP_PORT = 7708

game_active = False

players = [
    {"playerName": "Player_1", "playerScore": 0},
    {"playerName": "Player_2", "playerScore": 0},
    {"playerName": "Player_3", "playerScore": 0},
    {"playerName": "Player_4", "playerScore": 0},
    {"playerName": "Player_5", "playerScore": 0},
    {"playerName": "Player_6", "playerScore": 0},
    {"playerName": "Player_7", "playerScore": 0},
    {"playerName": "Player_8", "playerScore": 0},
    {"playerName": "Player_9", "playerScore": 0},
    {"playerName": "Player_10", "playerScore": 0},
    {"playerName": "Player_11", "playerScore": 0},
    {"playerName": "Player_12", "playerScore": 0},
    {"playerName": "Player_13", "playerScore": 0},
    {"playerName": "Player_14", "playerScore": 0},
    {"playerName": "Player_15", "playerScore": 0},
    {"playerName": "Player_16", "playerScore": 0},
    {"playerName": "Player_17", "playerScore": 0},
    {"playerName": "Player_18", "playerScore": 0}
]

# Keep track of all connected clients
connected_viewers = set()  # Browser viewers
connected_esp32 = {}       # ESP32 controllers (Dictionary)

sockets = [] # Array of dictionarys, index of array is the sequence it connects in
             # {"socket": web socket, "count": count used to see if packets dropped}


#Sends count packets on its own thread
def send_count(loop: asyncio.AbstractEventLoop):
    while(True):
        time.sleep(delay/1000)
        for connection in sockets:
            #asyncio.run( connection["socket"].send(str(connection["count"])) )

            asyncio.run_coroutine_threadsafe(connection["socket"].send(str(connection["count"])), loop) 
            connection["count"]=connection["count"]+1

# Regular function to sort players by score (highest to lowest)
def get_sorted_scores():
    sorted_players = sorted(players, key=lambda p: p["playerScore"], reverse=True)
    return {
        "type": "scores",
        "scores": sorted_players,
        "game_active": game_active,
        "esp32_connected": len(connected_esp32) > 0
    }

async def broadcast_scores():
    if connected_viewers:
        scores_data = get_sorted_scores()
        data = json.dumps(scores_data)
        
       # await asyncio.gather(
       #     *[viewer.send(data) for viewer in connected_viewers],
       #     return_exceptions=True
       # )

# Function to update a player's score
def update_player_score(player_name, points):
    # Update a player's score and return True if successful
    for player in players:
        if player["playerName"] == player_name:
            player["playerScore"] += points
            print(f"{player_name} scored {points} points! New score: {player['playerScore']}")
            return True
    print(f"Player '{player_name}' not found!")
    return False

# Asynchronous function to handle each WebSocket connection
async def handle_connection(websocket):
    print(f"Client connected from: {websocket.remote_address}")
    
    # Initially add to viewers (will move to ESP32 set if identified)
    connected_viewers.add(websocket)
    is_esp32 = False # never set to true, website wont update esp32 status correctly

    count = 0

    try:
        async for message in websocket:
            print(f"Received: {message}")
            
            try:
                data = json.loads(message)
                
                # Check if this is an ESP32 identifying itself
                if data.get("type") == "ready":
                    initial_id = data.get("id", "Unknown")
                    connected_esp32[websocket] = {"name": initial_id}
                    connected_viewers.discard(websocket) 
                    print(f"ESP32 Connected: {initial_id}")
                    sockets.append( {"socket": websocket, "count": 0} )

                # Handle IR Hits from ESP32
                elif data.get("type") == "ir_hit":
                    ir_id = data.get("ir_id")
                    
                    # Map IR ID (1-18) to Player Name (Player_1 - Player_18)
                    player_name = f"Player_{ir_id}"
                    points_to_add = 1  #  set how many points a hit is worth
                    
                    print(f"IR Signal {ir_id} received. Assigning to {player_name}")
                    
                    if update_player_score(player_name, points_to_add):
                        await broadcast_scores()
                        #  Send confirmation back to ESP32
                        #await websocket.send(json.dumps({
                        #    "status": "success", 
                        #    "message": f"Score updated for {player_name}"
                        #}))
                
                # Handle score updates from ESP32
                elif "PlayerWhoScored" in data and "points" in data:
                    player_name = data["PlayerWhoScored"]
                    points = data["points"]
                    
                    if update_player_score(player_name, points):
                        await broadcast_scores()
                        # Send confirmation back to ESP32
                        #await websocket.send(json.dumps({
                        #    "status": "success",
                        #    "message": f"{player_name} scored {points} points"
                        #}))
                    else:
                        await websocket.send(json.dumps({
                            "status": "error",
                            "message": f"Player {player_name} not found"
                        }))
                   
            except json.JSONDecodeError:
                print(f"Invalid JSON received: {message}")
                await websocket.send(json.dumps({
                    "status": "error",
                    "message": "Invalid JSON"
                }))



    except websockets.exceptions.ConnectionClosed:
        print("Client disconnected")
    finally:
        # Remove from appropriate set
        if is_esp32:
            if websocket in connected_esp32:
                del connected_esp32[websocket]

            print("ESP32 controller disconnected")
        else:
            connected_viewers.discard(websocket)

# Main async function to set up and run the server
async def main():
    hostname = socket.gethostname()
    local_ip = socket.gethostbyname(hostname)
    
    print(f"Starting servers...")
    print(f"Local IP: {local_ip}")
    print(f"WebSocket Port: {PORT}")
    print(f"HTTP Port: {HTTP_PORT}")
    print(f"Arduino should connect to: {local_ip}:{PORT}")
    print(f"Open browser to: http://{local_ip}:{HTTP_PORT}/BOB.html")
    print("-" * 50)
    
    
    # Create and start the WebSocket server
    server = await websockets.serve(
        handle_connection,
        "0.0.0.0",
        PORT,
        ping_interval=None
    )
    
    print(f"WebSocket server is listening on 0.0.0.0:{PORT}")
    print("Waiting for connections...")

    #await asyncio.to_thread(send_count())

    loop = asyncio.get_running_loop()
    threading.Thread(target=send_count, args=(loop,), daemon=True).start()
    await asyncio.Future()

if __name__ == "__main__":
    asyncio.run(main())
 
