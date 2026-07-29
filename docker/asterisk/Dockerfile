# Asterisk PBX (Faz 23) — SIP/PJSIP + ARI.
# Debian bookworm'ün asterisk paketi 20.x sürümüdür (ARI ve chan_pjsip dahil).
# gettext-base, entrypoint'in secret'ları template'lere enjekte etmesi için
# envsubst'ı sağlar (secrets .env'den gelir, config'e düz metin yazılmaz — Bölüm 3).
FROM debian:bookworm-slim

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        asterisk \
        gettext-base \
        curl \
    && rm -rf /var/lib/apt/lists/*

# Config template'leri ve entrypoint. Gerçek .conf dosyaları entrypoint
# tarafından (envsubst ile) çalışma anında üretilir.
COPY docker/asterisk/pjsip.conf.template /etc/asterisk/templates/pjsip.conf.template
COPY docker/asterisk/pjsip_trunk.conf.template /etc/asterisk/templates/pjsip_trunk.conf.template
COPY docker/asterisk/extensions.conf.template /etc/asterisk/templates/extensions.conf.template
COPY docker/asterisk/ari.conf.template /etc/asterisk/templates/ari.conf.template
COPY docker/asterisk/http.conf /etc/asterisk/http.conf
COPY docker/asterisk/rtp.conf /etc/asterisk/rtp.conf
COPY docker/asterisk/entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

# SIP (UDP 5060), ARI/HTTP (8088), RTP (10000-10200/udp — compose ile eşleşir).
EXPOSE 5060/udp 8088/tcp 10000-10200/udp

ENTRYPOINT ["/entrypoint.sh"]
