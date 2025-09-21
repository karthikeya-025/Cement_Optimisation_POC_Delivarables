# Use official Python runtime as a parent image
FROM python:3.13-slim

# Set the working directory in the container
WORKDIR /app

# Copy requirements file first to leverage Docker cache
COPY requirements.txt .

RUN apt-get update && apt-get install -y \
    build-essential \
    liblapack-dev \
    libblas-dev \
    gfortran \
    && rm -rf /var/lib/apt/lists/*

# Install any needed packages specified in requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# Copy the current directory contents into the container at /app
COPY . .

# Make port 8501 available to the world outside this container


# Define environment variable


# Health check to ensure the container is running
# Expose Cloud Run default port (use 8080 instead of 8501)
EXPOSE 8080


ENV PYTHONPATH=/app
# Health check to ensure the container is running
HEALTHCHECK CMD curl --fail http://localhost:8080/_stcore/health || exit 1

# Run streamlit when the container launches (bind to $PORT dynamically)
CMD ["sh", "-c", "streamlit run integrated_dashboard.py --server.port=$PORT --server.address=0.0.0.0"]
