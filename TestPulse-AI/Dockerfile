FROM python:3.12-slim

WORKDIR /opt/testpulse

COPY app ./app
COPY dashboard ./dashboard
COPY demo_app ./demo_app
COPY examples ./examples

ENV PORT=8080
EXPOSE 8080

CMD ["sh", "-c", "exec python -m app dashboard --host 0.0.0.0 --port ${PORT:-8080} --public-demo"]
