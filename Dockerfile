FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY paint_agent ./paint_agent
COPY legacy/chainlit_ui ./legacy/chainlit_ui
COPY data ./data

# Expose the port Cloud Run expects
EXPOSE 8080

# Run the preserved legacy Chainlit UI
CMD ["chainlit", "run", "legacy/chainlit_ui/app.py", "--host", "0.0.0.0", "--port", "8080"]
