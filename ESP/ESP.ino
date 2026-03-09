/*
 * IR Transceiver (Transmitter + Receiver) for ESP32 DEVKITC with WebSocket
 * - Select the "DOIT ESP32 DEVKIT V1" board to upload
 * * Features:
 * - Receives IR signals (Filters for NEC 1-18) and sends via WebSocket
 * - AUTO-TRANSMITS Random IR signals (1-18) every 2 seconds
 * - Receives WebSocket commands to transmit IR signals
 * * Hardware:
 * IR Receiver: Sensor -> GPIO 15
 * IR LED: TSAL6200 -> GPIO 25
 * * Required Libraries:
 * - IRremote by shirriff
 * - WebSockets by links2004
 * - WiFi by Arduino
 */

#define WEBSOCKETS_NETWORK_TYPE NETWORK_ESP32 

#include <WiFi.h>
#include <WebSocketsClient.h>
#include <IRremote.hpp>

// IR Configuration
const int IR_RECEIVE_PIN = 15;
const int IR_SEND_PIN = 25;

// WiFi Configuration -> update for whatever network the server is on
const char* ssid = "BOBD ARENA";
const char* password = "Churchill!940";

const char* IP_Address = "LAPTOP-M8ATVNT1.local"; // Update this for whatever computer the server is hosted

static unsigned long bounce_time = 0;

// WebSocket Configuration
WebSocketsClient webSocket;

const int squadronID = 1;

static int last_fired = 0;

static int count = 0;

#define SIGNAL_DELAY 200 //Milliseconds, must be > 70 to register hits even though signal is 68ms long

void webSocketEvent(WStype_t type, uint8_t * payload, size_t length) {
    switch(type) {
        case WStype_DISCONNECTED:
            Serial.println("WebSocket Disconnected! (Server Closed)");
            break;
            
        case WStype_CONNECTED:
             // Register as a generic ESP32 on connection
             webSocket.sendTXT("{\"type\":\"ready\", \"id\":\"Unassigned\"}");
             break;
            
        case WStype_TEXT:
            String command = String((char*)payload);

            if( command.toInt() != count  )
            {
              Serial.println("COUNT FAILED");
              webSocket.disconnect();
              while(1);
            }
            else
            {
              Serial.println(command);
            }

            count++;

            break;
    }
}

void setup() {
  Serial.begin(38400);
  delay(5000);

  pinMode(14, INPUT_PULLUP);
  
  Serial.println("\n=== ESP32 IR Transceiver Starting ===");
  
  // Initialize IR receiver
  IrReceiver.begin(IR_RECEIVE_PIN, ENABLE_LED_FEEDBACK);
  Serial.println("IR Receiver initialized on pin " + String(IR_RECEIVE_PIN));
  
  // Initialize IR transmitter
  IrSender.begin(IR_SEND_PIN);
  Serial.println("IR Transmitter initialized on pin " + String(IR_SEND_PIN));
  
  // Connect to WiFi
  Serial.print("Connecting to WiFi");
  WiFi.begin(ssid, password);
  
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }
  
  Serial.println("\nWiFi connected!");
  Serial.print("IP Address: ");
  Serial.println(WiFi.localIP());
  
  // Connect to WebSocket server
  webSocket.begin(IP_Address, 7707, "/");
  webSocket.onEvent(webSocketEvent);
  webSocket.setReconnectInterval(5000);
  
}

void loop() {
    webSocket.loop();

    if (IrReceiver.decode()) {
        
        uint16_t command = IrReceiver.decodedIRData.command;
        decode_type_t protocol = IrReceiver.decodedIRData.protocol;


        if (protocol == NEC && command >= 1 && command <= 18) {
            String jsonString = "{\"type\":\"ir_hit\", \"ir_id\":" + String(command) + "}";
            webSocket.sendTXT(jsonString);
            //Serial.println("Hit detected and sent: " + jsonString);
        } 
        
        IrReceiver.resume();
    }

    if( last_fired + SIGNAL_DELAY < millis() )
    { 
        uint8_t codeToSend;
        if (squadronID > 0) {
            codeToSend = squadronID; // Send assigned ID
        } else {
            codeToSend = random(1, 19); // Send random if unassigned
        }
        
        IrSender.sendNEC(0x00, codeToSend, 0);
        //Serial.println("Fired Shot as ID: " + String(codeToSend));
        bounce_time=millis();

        last_fired = millis();
    }
}
