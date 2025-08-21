from fastapi import FastAPI, WebSocket, WebSocketDisconnect
import uvicorn
import json
from datetime import datetime
import socket

app = FastAPI()

class ConnectionManager:
    def __init__(self):
        self.active_connections: list[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
        print(f"New connection established. Total connections: {len(self.active_connections)}")

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
        print(f"Connection disconnected. Remaining connections: {len(self.active_connections)}")

    async def send_personal_message(self, message: str, websocket: WebSocket):
        await websocket.send_text(message)

    async def broadcast(self, message: str):
        for connection in self.active_connections:
            await connection.send_text(message)

manager = ConnectionManager()

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    server_ip = "127.0.0.1"  # You can get this dynamically if needed
    
    try:
        while True:
            # Receive data from client
            data = await websocket.receive_text()
            
            # Print received message in one line with server IP, time, and data
            current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            print(f"Server IP: {server_ip} | Time: {current_time} | Received: {data}")
            
            # Process the received data
            try:
                json_data = json.loads(data)
                response = {
                    "status": "received",
                    "timestamp": datetime.now().isoformat(),
                    "echo": json_data,
                    "message": f"Server processed: {json_data.get('message', 'No message')}"
                }
            except json.JSONDecodeError:
                response = {
                    "status": "received",
                    "timestamp": datetime.now().isoformat(),
                    "echo": data,
                    "message": f"Server received text: {data}"
                }
            
            # Send response back to client
            await manager.send_personal_message(json.dumps(response), websocket)
            
    except WebSocketDisconnect:
        manager.disconnect(websocket)
        print("❌ Client disconnected")
    except Exception as e:
        print(f"❌ Error in websocket_endpoint: {e}")
        manager.disconnect(websocket)

@app.get("/")
async def root():
    return {"message": "WebSocket server is running. Connect to /ws", "active_connections": len(manager.active_connections)}

def is_port_available(port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        try:
            s.bind(('localhost', port))
            return True
        except OSError:
            return False

if __name__ == "__main__":
    # Find available port
    ports_to_try = [8000, 8001, 8002, 8080, 3000, 5000]
    port = None
    
    for p in ports_to_try:
        if is_port_available(p):
            port = p
            break
    
    if port:
        print(f"🚀 Starting WebSocket server on http://0.0.0.0:{port}")
        print(f"📡 WebSocket endpoint: ws://0.0.0.0:{port}/ws")
        print(f"🌐 Local access: http://127.0.0.1:{port}")
        print(f"📱 Network access: http://[your-ip]:{port}")
        uvicorn.run(app, host="0.0.0.0", port=port)  # Listen on all interfaces
    else:
        print("❌ No available ports found. Please close other applications using these ports.")