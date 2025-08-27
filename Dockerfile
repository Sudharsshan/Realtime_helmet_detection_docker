# Use an official Python runtime as a parent image
FROM python:3.9-slim

# Set the working directory in the container
WORKDIR /app

# Copy the current directory contents into the container at /app
COPY . /app

# Install any needed packages specified in requirements.txt
# We'll create a requirements.txt file for this
RUN pip install --no-cache-dir Flask pyserial opencv-python Pillow

# Expose the port the app runs on
EXPOSE 5000

# Specify that the container needs access to a serial device
# This is crucial for accessing the STM32
# We'll define this when we run the container

# Define the command to run the application
CMD ["python", "app.py"]