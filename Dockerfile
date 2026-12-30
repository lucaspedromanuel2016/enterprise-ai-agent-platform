FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py agent.py store.py fixtures.py enterprise_tools.py ./
CMD ["uvicorn", "app:app", "--host", "0.0.0.0"]
