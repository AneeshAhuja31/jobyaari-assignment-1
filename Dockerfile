FROM n8nio/n8n:latest

# Switch to root user
USER root

# Install Python, pip, Chromium & ChromeDriver
RUN apk add --no-cache \
    python3 \
    py3-pip \
    chromium \
    chromium-chromedriver

# Install Python libs (allow system-wide pip installs)
RUN pip3 install --no-cache-dir --break-system-packages selenium webdriver-manager

# Switch back to node user
USER node
