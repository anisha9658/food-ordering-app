FROM python:3.10-slim

WORKDIR /app

RUN apt-get update && apt-get install -y curl gcc build-essential

# This works because we will set build context as project root in docker-compose.yml!
COPY ../requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8501

CMD ["streamlit", "run", "streamlit_app.py", "--server.port=8501", "--server.address=0.0.0.0"]
