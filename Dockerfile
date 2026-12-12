FROM python:3.11-slim
WORKDIR /work
COPY src ./src
ENV PYTHONPATH=/work/src PYTHONDONTWRITEBYTECODE=1 ADLEDGER_DB=/var/lib/adledger/ledger.db
EXPOSE 8080
CMD ["python3", "-m", "adledger", "serve", "--host", "0.0.0.0"]
