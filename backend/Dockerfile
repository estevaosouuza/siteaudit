FROM python:3.12-slim

# System dependencies for Playwright, WeasyPrint, lxml
RUN apt-get update && apt-get install -y \
    gcc g++ \
    libxml2-dev libxslt-dev \
    libpango-1.0-0 libcairo2 libgdk-pixbuf2.0-0 \
    libffi-dev \
    nodejs npm \
    wget curl \
    && rm -rf /var/lib/apt/lists/*

# Install Lighthouse CLI
RUN npm install -g lighthouse

# Install Chrome for Playwright/Lighthouse
RUN wget -q -O - https://dl-ssl.google.com/linux/linux_signing_key.pub | apt-key add - && \
    echo "deb [arch=amd64] http://dl.google.com/linux/chrome/deb/ stable main" > /etc/apt/sources.list.d/google-chrome.list && \
    apt-get update && apt-get install -y google-chrome-stable && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Install Playwright browsers
RUN playwright install chromium
RUN playwright install-deps chromium

COPY . .

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
