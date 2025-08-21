import asyncio
import websockets
import json
from datetime import datetime
import time

async def find_and_connect():
    """Find available server and return connection and URI"""
    ports_to_try = [8000, 8001, 8002, 8080, 3000, 5000]
    
    for port in ports_to_try:
        uri = f"ws://127.0.0.1:{port}/ws"
        try:
            print(f"🔄 Trying to connect to {uri}")
            websocket = await websockets.connect(uri)
            print(f"✅ Connected to WebSocket server at {uri}")
            return websocket, uri
        except ConnectionRefusedError:
            print(f"❌ Connection refused on port {port}")
            continue
        except Exception as e:
            print(f"❌ Error on port {port}: {e}")
            continue
    
    raise ConnectionError("❌ Could not connect to server on any port. Make sure the server is running.")

async def send_messages_1_to_10():
    """Send messages 1 to 10 with reconnection capability"""
    try:
        websocket, uri = await find_and_connect()
        
        # Send messages from 1 to 10
        for i in range(1, 11):
            try:
                message = {
                    "message_number": i,
                    "content": f"Message {i}",
                    "timestamp": datetime.now().isoformat(),
                    "client_id": "client_001"
                }
                
                await websocket.send(json.dumps(message))
                print(f"📤 Sent message {i}: {message}")
                
                # Wait for response
                response = await websocket.recv()
                response_data = json.loads(response)
                print(f"📨 Server response: {response_data['message']}")
                
                # Wait 1 second between messages
                await asyncio.sleep(1)
                
            except (websockets.exceptions.ConnectionClosed, websockets.exceptions.ConnectionClosedError) as e:
                print(f"⚠️ Connection lost during message {i}. Attempting to reconnect...")
                await websocket.close()
                
                # Try to reconnect
                try:
                    websocket, uri = await find_and_connect()
                    print(f"🔄 Reconnected! Resending message {i}")
                    
                    # Resend the current message
                    await websocket.send(json.dumps(message))
                    print(f"📤 Resent message {i}: {message}")
                    
                    response = await websocket.recv()
                    response_data = json.loads(response)
                    print(f"📨 Server response: {response_data['message']}")
                    
                except Exception as reconnect_error:
                    print(f"❌ Failed to reconnect: {reconnect_error}")
                    return
        
        print("✅ Successfully sent all messages from 1 to 10")
        await websocket.close()
        
    except ConnectionError as e:
        print(str(e))
    except Exception as e:
        print(f"❌ Unexpected error: {e}")

async def continuous_client():
    """Continuous client with auto-reconnection"""
    counter = 0
    websocket = None
    uri = None
    
    while True:
        try:
            # Connect if not connected
            if websocket is None or websocket.closed:
                if websocket:
                    await websocket.close()
                websocket, uri = await find_and_connect()
            
            # Send periodic data
            data = {
                "message": f"Periodic update {counter}",
                "counter": counter,
                "timestamp": datetime.now().isoformat(),
                "sensor_data": {
                    "temperature": 20 + (counter % 10),
                    "humidity": 50 + (counter % 20)
                }
            }
            
            await websocket.send(json.dumps(data))
            print(f"📤 Sent periodic data: {data}")
            
            # Wait for response
            response = await websocket.recv()
            response_data = json.loads(response)
            print(f"📨 Server response: {response_data['message']}")
            
            counter += 1
            print(f"⏳ Waiting 5 seconds before next message...")
            await asyncio.sleep(5)  # Send every 5 seconds
            
        except KeyboardInterrupt:
            print("🛑 Client stopped by user")
            if websocket:
                await websocket.close()
            return
            
        except (websockets.exceptions.ConnectionClosed, websockets.exceptions.ConnectionClosedError):
            print("⚠️ Connection lost. Will attempt to reconnect on next iteration...")
            websocket = None
            await asyncio.sleep(2)  # Wait before reconnecting
            
        except ConnectionError as e:
            print(str(e))
            print("⏳ Waiting 10 seconds before retry...")
            await asyncio.sleep(10)
            
        except Exception as e:
            print(f"❌ Error: {e}")
            websocket = None
            await asyncio.sleep(2)

async def interactive_client():
    """Interactive client that can reconnect and send custom messages"""
    websocket = None
    
    print("🤖 Interactive WebSocket Client")
    print("Commands:")
    print("  'connect' - Connect to server")
    print("  'disconnect' - Disconnect from server")
    print("  'send <message>' - Send a message")
    print("  'status' - Check connection status")
    print("  'quit' - Exit client")
    
    while True:
        try:
            command = input("\n> ").strip().lower()
            
            if command == 'quit':
                if websocket:
                    await websocket.close()
                print("👋 Goodbye!")
                break
                
            elif command == 'connect':
                if websocket and not websocket.closed:
                    print("✅ Already connected!")
                else:
                    try:
                        if websocket:
                            await websocket.close()
                        websocket, uri = await find_and_connect()
                    except ConnectionError as e:
                        print(str(e))
                        
            elif command == 'disconnect':
                if websocket and not websocket.closed:
                    await websocket.close()
                    print("✅ Disconnected from server")
                else:
                    print("❌ Not connected to any server")
                    
            elif command == 'status':
                if websocket and not websocket.closed:
                    print("✅ Connected to server")
                else:
                    print("❌ Not connected")
                    
            elif command.startswith('send '):
                message_text = command[5:]  # Remove 'send '
                
                if not websocket or websocket.closed:
                    print("❌ Not connected. Use 'connect' first.")
                    continue
                
                try:
                    message = {
                        "content": message_text,
                        "timestamp": datetime.now().isoformat(),
                        "client_id": "interactive_client"
                    }
                    
                    await websocket.send(json.dumps(message))
                    print(f"📤 Sent: {message_text}")
                    
                    response = await websocket.recv()
                    response_data = json.loads(response)
                    print(f"📨 Server response: {response_data['message']}")
                    
                except (websockets.exceptions.ConnectionClosed, websockets.exceptions.ConnectionClosedError):
                    print("⚠️ Connection lost during send. Try 'connect' to reconnect.")
                    websocket = None
                    
            else:
                print("❌ Unknown command. Available: connect, disconnect, send <message>, status, quit")
                
        except KeyboardInterrupt:
            print("\n🛑 Use 'quit' to exit properly")
        except Exception as e:
            print(f"❌ Error: {e}")

if __name__ == "__main__":
    print("🤖 WebSocket Client")
    print("Choose client mode:")
    print("1. Send messages 1 to 10")
    print("2. Continuous sending (Ctrl+C to stop)")  
    print("3. Interactive mode")
    
    choice = input("Enter choice (1, 2, or 3): ").strip()
    
    if choice == "2":
        print("🔄 Starting continuous client...")
        asyncio.run(continuous_client())
    elif choice == "3":
        print("🔄 Starting interactive client...")
        asyncio.run(interactive_client())
    else:
        print("🔄 Starting client to send messages 1 to 10...")
        asyncio.run(send_messages_1_to_10())