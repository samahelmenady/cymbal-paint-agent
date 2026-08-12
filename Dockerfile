FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Expose the port Cloud Run expects
EXPOSE 8080

# Command to run Chainlit on the correct port and host
CMD ["chainlit", "run", "chainlit_ui/app.py", "--host", "0.0.0.0", "--port", "8080"]
