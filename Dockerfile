# Shadowverse: Worlds Beyond — Two-Stage Production Image (Rust swb-core PyO3 + Python 3.12)
FROM rust:1.85-slim AS swb-builder

WORKDIR /build/vendor/swb-core
COPY vendor/swb-core/Cargo.toml vendor/swb-core/Cargo.lock ./
COPY vendor/swb-core/src ./src

# PyO3 uses abi3-py312; cdylib builds cleanly on Linux with zero Python headers needed
RUN cargo build --release --features python

FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8080 \
    HOST=0.0.0.0 \
    CLOUD_MODE=1 \
    CARD_IMG_EXT=webp

WORKDIR /app

COPY byd_sim/ ./byd_sim/
COPY --from=swb-builder /build/vendor/swb-core/target/release/libswb_core.so ./byd_sim/swb_core.so
COPY vendor/swb-core/data/bundle.json ./vendor/swb-core/data/bundle.json
COPY official_cards/chs.json official_cards/en.json official_cards/ja.json official_cards/image_index_chs.json official_cards/image_index_en.json official_cards/image_index_ja.json ./official_cards/

# Remove local dev cache/state/Windows binary artifacts if present in context
RUN rm -rf byd_sim/cache byd_sim/saved_decks.json byd_sim/__pycache__ byd_sim/*.pyd byd_sim/*.dll

EXPOSE 8080

# Listens on 0.0.0.0:$PORT (Cloud Run requirement)
CMD ["python", "-m", "byd_sim.server"]
