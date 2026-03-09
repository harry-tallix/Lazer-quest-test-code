# ESP32
The ESP32 firmware is designed to connect to the server than check each message it receives for against an incrementing count. if a number is missed it can be assumed that a packet was dropped and the ESP disconnects. The best way to see this is to watch the UART output from the ESP32.

The ESP32 will fire at a rate is controlled by the SIGNAL_DELAY definition. 

# Server
 There are two possible server files, Server.py creates a new thread for each device that joins and sends it packets containing an incrementing number, the server can still recieve hit detection packets while doing this. This will dramtically increase overall network traffic and can be used to stress test the network.

 Server.py just receives so you can see the impact of different fire rates on the network.

# Wireshark

The best tool I've found for looking at network traffic is [wireshark](https://www.wireshark.org/), just connect it to the network the ESP32s are on and it will collect a packet dump of everything sent over the network.

You can get a brief general overview by going to Statistics -> Capture File Properties. 