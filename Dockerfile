FROM python:3.9-slim

WORKDIR /app

# Install system dependencies for PDF processing
RUN apt-get update && apt-get install -y \
    libpdf-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python packages
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application files
COPY . .

# Expose port for Streamlit
EXPOSE 7860

# Set environment variables for Streamlit
ENV STREAMLIT_SERVER_PORT=7860
ENV STREAMLIT_SERVER_ADDRESS=0.0.0.0
ENV STREAMLIT_SERVER_HEADLESS=true
ENV STREAMLIT_THEME_primaryColor="#FF6B35"
ENV STREAMLIT_THEME_backgroundColor="#FFFFFF"
ENV STREAMLIT_THEME_secondaryBackgroundColor="#F0F2F6"
ENV STREAMLIT_THEME_textColor="#262730"

# Run Streamlit app
CMD ["streamlit", "run", "app.py"]
