FROM python:3.10-slim

WORKDIR /app

COPY requirements.txt .

RUN pip install --upgrade pip

RUN apt-get update 

RUN pip install -r requirements.txt

COPY . .

ENV PYTHONPATH = "${PYTHONPATH}:/app/"

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]

