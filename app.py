import serial
import cv2
import numpy as np
import time
from flask import Flask, Response
from PIL import Image

# Configuration
SERIAL_PORT = '/dev/ttyACM0'  # This is the standard Linux device for the STM32's VCP
BAUD_RATE = 115200
WIDTH = 224
HEIGHT = 224

# Initialize Flask app
app = Flask(__name__)

# Function to read and process a single frame from the serial port
def read_frame():
    try:
        ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=0.1)
        print(f"Connected to serial port {SERIAL_PORT}")
    except serial.SerialException as e:
        print(f"Error connecting to serial port: {e}")
        return None

    frame_data = b''
    start_marker = b'\xDE\xAD\xBE\xEF'
    
    while True:
        try:
            # Read until the start marker is found
            data = ser.read_until(start_marker)
            if start_marker in data:
                print("Start marker found. Reading frame...")
                # Read the exact amount of data for the frame
                frame_data = ser.read(WIDTH * HEIGHT * 2)

                # Check if we got the full frame data
                if len(frame_data) == WIDTH * HEIGHT * 2:
                    print("Full frame received.")
                    break
                else:
                    print(f"Incomplete frame received. Expected {WIDTH * HEIGHT * 2}, got {len(frame_data)}")

        except serial.SerialException as e:
            print(f"Serial read error: {e}")
            ser.close()
            return None
    
    ser.close()

    # Convert RGB565 to RGB888 and create a PIL Image
    # This is a bit of a hacky but fast conversion.
    frame_np = np.frombuffer(frame_data, dtype=np.uint16).reshape((HEIGHT, WIDTH))
    
    R = ((frame_np >> 11) & 0x1F).astype(np.uint8) << 3
    G = ((frame_np >> 5) & 0x3F).astype(np.uint8) << 2
    B = (frame_np & 0x1F).astype(np.uint8) << 3
    
    rgb_frame = np.stack([R, G, B], axis=-1)
    
    pil_image = Image.fromarray(rgb_frame)
    
    return pil_image

# Generator function for the video stream
def generate_frames():
    while True:
        image = read_frame()
        if image:
            # Convert PIL image to JPEG format for streaming
            ret, buffer = cv2.imencode('.jpg', np.array(image))
            frame = buffer.tobytes()

            # Yield the frame in a byte stream format for the browser
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n')
        else:
            time.sleep(0.5)

# Flask route for the video feed
@app.route('/video_feed')
def video_feed():
    # Return a streaming response with the camera frames
    return Response(generate_frames(),
                    mimetype='multipart/x-mixed-replace; boundary=frame')

# Flask route for the main page
@app.route('/')
def index():
    return """
    <html>
      <head>
        <title>STM32 Camera Feed</title>
      </head>
      <body>
        <h1>STM32 Real-Time Camera Feed</h1>
        <img src="/video_feed" width="{}">
      </body>
    </html>
    """.format(WIDTH)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False)