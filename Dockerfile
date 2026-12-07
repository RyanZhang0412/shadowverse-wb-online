# Shadowverse: Worlds Beyond — Cloud Run Production Image (~6.8 MB app payload)
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8080 \
    HOST=0.0.0.0 \
    CLOUD_MODE=1 \
    CARD_IMG_EXT=webp

WORKDIR /app

# Copy only the zero-dependency Python simulator + official card metadata JSON (chs / en / ja)
COPY byd_sim/ ./byd_sim/
COPY official_cards/chs.json official_cards/en.json official_cards/ja.json official_cards/image_index_chs.json official_cards/image_index_en.json official_cards/image_index_ja.json ./official_cards/

# Remove any local dev cache or saved_decks if accidentally present
RUN rm -rf byd_sim/cache byd_sim/saved_decks.json byd_sim/__pycache__

EXPOSE 8080

# Listens on 0.0.0.0:$PORT (Cloud Run requirement)
CMD ["python", "-m", "byd_sim.server"]
