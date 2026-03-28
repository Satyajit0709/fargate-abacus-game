FROM python:3.9-slim

WORKDIR /app

# Install dependencies
COPY app/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY app/backend_app.py .

# Environment variables (override with docker-compose or runtime)
ENV DB_HOST=database
ENV DB_NAME=abacus_game
ENV DB_USER=postgres
ENV DB_PASSWORD=password123
ENV DB_PORT=5432
ENV SECRET_KEY=your-secret-key-here

EXPOSE 5000

CMD ["python", "backend_app.py"]
