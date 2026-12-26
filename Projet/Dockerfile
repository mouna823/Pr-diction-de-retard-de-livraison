# Même version de Python que sur les postes, en version légère
FROM python:3.11-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1

# Les bibliothèques d'abord : elles changent rarement, Docker garde cette couche en cache
COPY requirements-docker.txt .
RUN pip install --no-cache-dir -r requirements-docker.txt

# Le code ensuite. Le modèle, les données et les clés arrivent au lancement.
COPY pyproject.toml ./
COPY retard/ retard/
COPY ui/ ui/
COPY corpus/ corpus/

# Un utilisateur sans droits d'administration
RUN useradd --create-home app && mkdir logs index && chown app logs index
USER app

EXPOSE 8000
CMD ["uvicorn", "retard.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
