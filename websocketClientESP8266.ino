#include <ESP8266WiFi.h>
#include <WebSocketsClient.h>
#include <ArduinoJson.h>
#include <ESP8266HTTPClient.h>
#include <WiFiClient.h>

// WiFi credentials
const char* ssid = "Atiye";        // Replace with your WiFi SSID
const char* password = "@Tiye$98"; // Replace with your WiFi password

// WebSocket server details
const char* websocket_server = "172.20.10.2"; // Replace with your server IP
const int websocket_port = 8000;                // Replace with your server port
const char* websocket_path = "/ws";

WebSocketsClient webSocket;

bool isConnected = false;
int messageCounter = 0;
unsigned long lastMessageTime = 0;
const unsigned long MESSAGE_INTERVAL = 500; // Send message every 0.5 seconds

void setup() {
    Serial.begin(115200);
    Serial.println();
    Serial.println("ESP8266 WebSocket Client Starting...");
    
    // Connect to WiFi
    WiFi.begin(ssid, password);
    Serial.print("Connecting to WiFi");
    
    while (WiFi.status() != WL_CONNECTED) {
        delay(500);
        Serial.print(".");
    }
    
    Serial.println();
    Serial.print("WiFi connected! IP address: ");
    Serial.println(WiFi.localIP());
    Serial.print("MAC Address: ");
    Serial.println(WiFi.macAddress());
    
    // Initialize WebSocket connection
    webSocket.begin(websocket_server, websocket_port, websocket_path);
    webSocket.onEvent(webSocketEvent);
    webSocket.setReconnectInterval(5000); // Try to reconnect every 5 seconds
    webSocket.enableHeartbeat(15000, 3000, 2); // Enable heartbeat
    
    Serial.println("WebSocket client initialized");
    Serial.println("Available commands: restart, status, send <message>, help");
}

void loop() {
    webSocket.loop();
    
    // Handle serial commands
    handleSerialCommands();
    
    // Send messages 1 to 10 if connected
    if (isConnected && messageCounter < 10) {
        if (millis() - lastMessageTime > MESSAGE_INTERVAL) {
            sendMessage();
            lastMessageTime = millis();
        }
    }
    
    // Yield to prevent watchdog reset
    yield();
}

void webSocketEvent(WStype_t type, uint8_t * payload, size_t length) {
    switch(type) {
        case WStype_DISCONNECTED:
            Serial.println("[WebSocket] Disconnected from server");
            isConnected = false;
            break;
            
        case WStype_CONNECTED:
            Serial.printf("[WebSocket] Connected to server: %s\n", payload);
            isConnected = true;
            messageCounter = 0; // Reset counter on new connection
            break;
            
        case WStype_TEXT:
            Serial.printf("[WebSocket] Received: %s\n", payload);
            handleServerResponse((char*)payload);
            break;
            
        case WStype_BIN:
            Serial.printf("[WebSocket] Received binary data, length: %u\n", length);
            break;
            
        case WStype_PING:
            Serial.println("[WebSocket] Received ping");
            break;
            
        case WStype_PONG:
            Serial.println("[WebSocket] Received pong");
            break;
            
        case WStype_ERROR:
            Serial.printf("[WebSocket] Error: %s\n", payload);
            break;
            
        default:
            Serial.printf("[WebSocket] Unknown event type: %d\n", type);
            break;
    }
}

void sendMessage() {
    messageCounter++;
    
    // Create JSON message (smaller buffer for ESP8266)
    DynamicJsonDocument doc(512);
    doc["message_number"] = messageCounter;
    doc["content"] = "Message " + String(messageCounter);
    doc["timestamp"] = getTimestamp();
    doc["client_id"] = "ESP8266_" + WiFi.macAddress();
    
    // Device info (ESP8266 specific)
    JsonObject device_info = doc.createNestedObject("device_info");
    device_info["chip_id"] = ESP.getChipId();
    device_info["flash_chip_id"] = ESP.getFlashChipId();
    device_info["free_heap"] = ESP.getFreeHeap();
    device_info["wifi_rssi"] = WiFi.RSSI();
    device_info["cpu_freq"] = ESP.getCpuFreqMHz();
    
    String jsonString;
    serializeJson(doc, jsonString);
    
    Serial.printf("[ESP8266] Sending message %d: %s\n", messageCounter, jsonString.c_str());
    webSocket.sendTXT(jsonString);
    
    if (messageCounter >= 10) {
        Serial.println("[ESP8266] All messages sent! (1-10 completed)");
        Serial.println("[ESP8266] Type 'restart' to send again or 'help' for commands");
    }
}

void handleServerResponse(String response) {
    DynamicJsonDocument doc(512);
    DeserializationError error = deserializeJson(doc, response);
    
    if (error) {
        Serial.printf("[JSON] Parse error: %s\n", error.c_str());
        return;
    }
    
    if (doc.containsKey("message")) {
        Serial.printf("[Server Response] %s\n", doc["message"].as<String>().c_str());
    }
    
    if (doc.containsKey("echo") && doc["echo"].containsKey("message_number")) {
        int echoedNumber = doc["echo"]["message_number"];
        Serial.printf("[Server] Confirmed receipt of message %d\n", echoedNumber);
    }
}

String getTimestamp() {
    // Simple timestamp (milliseconds since boot)
    // For real timestamp, you could use NTP
    return String(millis());
}

// Function to restart message sending
void restartMessaging() {
    messageCounter = 0;
    lastMessageTime = 0;
    Serial.println("[ESP8266] Restarting message sequence (1-10)");
}

// Function to send a custom message
void sendCustomMessage(String customText) {
    if (!isConnected) {
        Serial.println("[ESP8266] Not connected to server!");
        return;
    }
    
    DynamicJsonDocument doc(512);
    doc["message_type"] = "custom";
    doc["content"] = customText;
    doc["timestamp"] = getTimestamp();
    doc["client_id"] = "ESP8266_" + WiFi.macAddress();
    
    String jsonString;
    serializeJson(doc, jsonString);
    
    Serial.printf("[ESP8266] Sending custom message: %s\n", jsonString.c_str());
    webSocket.sendTXT(jsonString);
}

// Handle Serial commands for testing
void handleSerialCommands() {
    if (Serial.available()) {
        String command = Serial.readStringUntil('\n');
        command.trim();
        command.toLowerCase();
        
        if (command == "restart") {
            restartMessaging();
        } else if (command == "status") {
            Serial.printf("[Status] Connected: %s, Messages sent: %d/10\n", 
                         isConnected ? "Yes" : "No", messageCounter);
            Serial.printf("[Status] WiFi: %s, RSSI: %d dBm\n", 
                         WiFi.localIP().toString().c_str(), WiFi.RSSI());
            Serial.printf("[Status] Free Heap: %d bytes, Chip ID: %d\n", 
                         ESP.getFreeHeap(), ESP.getChipId());
        } else if (command.startsWith("send ")) {
            String customMsg = command.substring(5);
            sendCustomMessage(customMsg);
        } else if (command == "reconnect") {
            Serial.println("[ESP8266] Forcing reconnection...");
            webSocket.disconnect();
            delay(1000);
            webSocket.begin(websocket_server, websocket_port, websocket_path);
        } else if (command == "help") {
            Serial.println("[Commands] Available commands:");
            Serial.println("  restart    - Restart message sequence (1-10)");
            Serial.println("  status     - Show connection and system status");
            Serial.println("  send <text> - Send custom message");
            Serial.println("  reconnect  - Force WebSocket reconnection");
            Serial.println("  help       - Show this help");
        } else if (command.length() > 0) {
            Serial.println("[Error] Unknown command. Type 'help' for available commands.");
        }
    }
}

// Function to get WiFi connection info
void printWiFiInfo() {
    Serial.println("[WiFi Info]");
    Serial.printf("  SSID: %s\n", WiFi.SSID().c_str());
    Serial.printf("  IP: %s\n", WiFi.localIP().toString().c_str());
    Serial.printf("  Gateway: %s\n", WiFi.gatewayIP().toString().c_str());
    Serial.printf("  Subnet: %s\n", WiFi.subnetMask().toString().c_str());
    Serial.printf("  DNS: %s\n", WiFi.dnsIP().toString().c_str());
    Serial.printf("  MAC: %s\n", WiFi.macAddress().c_str());
    Serial.printf("  RSSI: %d dBm\n", WiFi.RSSI());
}