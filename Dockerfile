FROM python:3.12-slim

WORKDIR /app

# Build this image from the workspace root, so the bundled knowledge
# base can be copied in:
#   cd ~/workspace && docker build -f build-first-ai-app/Dockerfile .
#
# torch is installed from the CPU index. The image is large (about
# 2 GB) because it carries the local model runtime. That is the honest
# cost of running without any API key.

COPY build-first-ai-app/requirements.txt build-first-ai-app/requirements-dev.txt ./
RUN pip install --no-cache-dir -r requirements.txt \
    --extra-index-url https://download.pytorch.org/whl/cpu

COPY build-first-ai-app/src/ ./src/
COPY build-first-ai-app/data/ ./data/
COPY build-first-ai-app/templates/ ./templates/
COPY build-first-ai-app/static/ ./static/
COPY build-first-ai-app/knowledge-base/ ./knowledge-base/

ENV MUSTAQBIL_FELLOWSHIPS_DIR=/app/knowledge-base
ENV PORT=5000
EXPOSE 5000

CMD ["python", "src/app.py"]
